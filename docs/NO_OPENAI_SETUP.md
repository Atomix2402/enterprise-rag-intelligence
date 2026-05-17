# Running Without OpenAI

You do **not** need an OpenAI API key. The system works in three tiers:

## Tier 1 — Template + extractive (default, zero setup)

Works immediately after `pip install` and `ingest`.

```bash
# Short factual answer from retrieved chunks
python scripts/cli.py ask "What was Q3 API latency?" --user dave.ops

# Full explanation: concepts, why it works, vs naive RAG, challenge edge
python scripts/cli.py ask "Explain hybrid retrieval and why it beats vector-only RAG" --explain
```

**`--explain`** (or questions with *explain*, *why*, *compare*, *advantage*) returns structured sections:

1. Evidence from your authorized data  
2. Concept breakdown (RAG, hybrid, RBAC, routing, rerank)  
3. Why naive RAG fails in enterprise  
4. Benefits for this scenario  
5. Competitive edge for the challenge  

Set `LLM_PROVIDER=template` in `.env` to always use this mode.

---

## Tier 2 — Ollama (free, local, better prose)

1. Install [Ollama](https://ollama.com)  
2. Pull a small model:

```bash
ollama pull llama3.2:3b
```

3. Ensure Ollama is running (`ollama serve` or the desktop app).  
4. In `.env`:

```env
LLM_PROVIDER=auto
OLLAMA_MODEL=llama3.2:3b
```

5. Ask questions — the system auto-detects Ollama and uses it for answers and explanations.

Other models: `mistral`, `phi3`, `gemma2:2b` (use whatever you have pulled).

---

## Tier 3 — OpenAI (optional)

Only if you have a key:

```env
LLM_PROVIDER=auto
OPENAI_API_KEY=sk-...
```

`auto` tries **Ollama first**, then OpenAI, then template.

---

## Provider priority (`LLM_PROVIDER=auto`)

```
Ollama (local, free) → OpenAI (if key) → Template/extractive
```

Embeddings and reranking always use **local Hugging Face models** (no OpenAI).

---

## Example explain commands

```bash
python scripts/cli.py ask "Why is RBAC important for enterprise RAG?" --explain
python scripts/cli.py ask "Compare this system to naive vector-only RAG" -e
python scripts/cli.py ask "What edge does hybrid search give for this challenge?" --user carol.security
```

API:

```json
POST /query
{
  "question": "Explain how query routing works and why it helps",
  "user_id": "dave.ops",
  "mode": "explain"
}
```
