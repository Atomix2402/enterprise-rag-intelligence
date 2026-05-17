from enterprise_rag.generation.faithfulness import faithfulness_score
from enterprise_rag.models.schemas import Citation, DataSourceType


def test_faithfulness_high_when_grounded():
    citations = [
        Citation(
            chunk_id="1",
            source_path="/a",
            source_type=DataSourceType.REPORT,
            title="t",
            excerpt="API gateway p99 latency improved to 285ms",
            confidence=0.9,
        )
    ]
    answer = "The API gateway p99 latency improved to 285ms."
    assert faithfulness_score(answer, citations) > 0.5
