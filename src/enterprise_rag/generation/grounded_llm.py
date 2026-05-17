from __future__ import annotations

from enterprise_rag.config import Settings
from enterprise_rag.generation.explainer import (
    build_explain_user_prompt,
    build_template_explanation,
    EXPLAIN_SYSTEM,
)
from enterprise_rag.generation.local_llm import generate_with_fallback
from enterprise_rag.models.schemas import Citation, RetrievalHit

ANSWER_SYSTEM = """You are an enterprise knowledge assistant. Answer ONLY using the provided context.
If the context is insufficient, say you do not have enough authorized information.
Never invent facts, numbers, or policy details. Cite sources using [n] notation."""


class GroundedGenerator:
    def __init__(self, settings: Settings):
        self.settings = settings

    def _build_context(self, hits: list[RetrievalHit]) -> tuple[str, list[Citation]]:
        blocks: list[str] = []
        citations: list[Citation] = []
        for i, hit in enumerate(hits, 1):
            score = hit.rerank_score if hit.rerank_score is not None else hit.fused_score
            excerpt = hit.chunk.text[:400].replace("\n", " ")
            blocks.append(f"[{i}] ({hit.chunk.source_type.value}) {hit.chunk.title}\n{hit.chunk.text}")
            citations.append(
                Citation(
                    chunk_id=hit.chunk.chunk_id,
                    source_path=hit.chunk.source_path,
                    source_type=hit.chunk.source_type,
                    title=hit.chunk.title,
                    excerpt=excerpt,
                    confidence=min(1.0, max(0.0, float(score))),
                )
            )
        return "\n\n---\n\n".join(blocks), citations

    def _extractive_answer(self, hits: list[RetrievalHit]) -> str:
        if not hits:
            return "I could not find relevant information in your authorized data sources."
        parts = [
            f"**{hits[0].chunk.title}** ({hits[0].chunk.source_type.value})\n",
            hits[0].chunk.text[:700],
        ]
        if len(hits) > 1:
            parts.append(f"\n**Also relevant:** {hits[1].chunk.title}\n")
            parts.append(hits[1].chunk.text[:400])
        return "\n".join(parts)

    def generate(
        self,
        question: str,
        hits: list[RetrievalHit],
        *,
        explain: bool = False,
        intent: str = "general_enterprise",
    ) -> tuple[str, list[Citation], float, str]:
        """
        Returns: answer, citations, confidence, llm_provider
        (provider: ollama | openai | template | extractive)
        """
        context, citations = self._build_context(hits)
        if not hits:
            if explain:
                text = build_template_explanation(question, [], [], intent=intent)
                return text, [], 0.0, "template"
            return "No authorized documents matched your query.", [], 0.0, "extractive"

        avg_conf = sum(c.confidence for c in citations) / len(citations)

        if explain:
            system = EXPLAIN_SYSTEM
            user = build_explain_user_prompt(question, context, intent)
            text, provider = generate_with_fallback(self.settings, system, user)
            if text:
                return text, citations, avg_conf, provider
            text = build_template_explanation(question, hits, citations, intent=intent)
            return text, citations, avg_conf, "template"

        # Standard answer mode
        user = f"Context:\n{context}\n\nQuestion: {question}"
        text, provider = generate_with_fallback(self.settings, ANSWER_SYSTEM, user)
        if text:
            return text, citations, avg_conf, provider

        return self._extractive_answer(hits), citations, avg_conf, "extractive"
