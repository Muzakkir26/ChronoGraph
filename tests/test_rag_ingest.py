"""Messages -> extractor -> graph -> RAG engine, on the 2023 AWS to GCP history.

The live tests at the bottom need Neo4j (RUN_NEO4J_TESTS=1).
"""

from __future__ import annotations

import json
import os

import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from rag import ingest
from rag.chain import TemporalQAChain
from rag.cypher_guard import validate_cypher
from rag.prompts import CYPHER_EXAMPLES
from rag.timeline import build_timeline

HEADLINE = "Why did we move from AWS to GCP in 2023, and what were the main concerns?"

live = pytest.mark.skipif(
    os.getenv("RUN_NEO4J_TESTS") != "1",
    reason="Set RUN_NEO4J_TESTS=1 with Neo4j running to load and query the 2023 history.",
)


class FakeOllama:
    def __init__(self, available: bool, triples: list[dict] | None = None) -> None:
        self.available = available
        self.triples = triples or []
        self.checks = 0
        self.calls = 0

    def is_available(self) -> bool:
        self.checks += 1
        return self.available

    def generate_triples(self, system: str, user: str) -> dict:
        self.calls += 1
        return {"success": True, "triples": self.triples}


class FakeTx:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def run(self, query: str, **params):
        self.calls.append((query, params))
        return self

    def consume(self) -> None:
        return None


def rule_records():
    return ingest.extract_records(ingest.read_messages(), use_llm=False)


def test_every_message_becomes_a_record_citing_itself() -> None:
    messages = ingest.read_messages()
    records, modes = rule_records()
    assert [r.message.id for r in records] == [m["id"] for m in messages]
    assert modes == {"fallback": len(messages)}
    assert all(t.source_id == r.message.id for r in records for t in r.triples)


def test_offline_ollama_is_checked_once_then_rules_are_used() -> None:
    client = FakeOllama(available=False)
    _, modes = ingest.extract_records(ingest.read_messages()[:5], client=client)
    assert (client.checks, client.calls) == (1, 0)
    assert modes == {"fallback": 5}


def test_llm_triples_are_used_when_ollama_is_up() -> None:
    message = ingest.read_messages()[0]
    triple = {
        "subject": {"label": "Person", "id": "ananya", "name": "Ananya"},
        "relation": "ARGUED_AGAINST",
        "object": {"label": "Technology", "id": "aws", "name": "AWS"},
        "timestamp": message["timestamp"],
        "source_id": message["id"],
    }
    records, modes = ingest.extract_records([message], client=FakeOllama(True, [triple]))
    assert modes == {"ollama": 1}
    assert [t.relation for t in records[0].triples] == ["ARGUED_AGAINST"]


def test_old_facts_of_a_message_are_cleared_before_writing() -> None:
    pytest.importorskip("neo4j")
    record = rule_records()[0][0]
    tx = FakeTx()
    ingest.replace_record(tx, record)
    assert tx.calls[0] == (ingest.CLEAR_MESSAGE_FACTS, {"source_id": record.message.id})
    assert sum("DELETE" in query for query, _ in tx.calls) == 1
    assert len(tx.calls) > 1


def test_dry_run_never_connects(monkeypatch, capsys) -> None:
    monkeypatch.setattr(ingest, "load_records", lambda *a: pytest.fail("dry run wrote to Neo4j"))
    assert ingest.main(["--dry-run", "--no-llm"]) == 0
    assert "nothing written" in capsys.readouterr().out


def test_messages_file_must_be_a_list(tmp_path) -> None:
    path = tmp_path / "messages.json"
    path.write_text(json.dumps({"id": "x"}), encoding="utf-8")
    with pytest.raises(ValueError, match="JSON array"):
        ingest.read_messages(path)


# --- Live Neo4j ---------------------------------------------------------------

@pytest.fixture(scope="module")
def reader():
    from rag.config import RagSettings
    from rag.graph_client import Neo4jReader

    settings = RagSettings.from_env()
    records, _ = rule_records()
    ingest.load_records(records, settings)
    reader = Neo4jReader(settings)
    yield reader
    reader.close()


@live
def test_live_headline_question_gets_the_reasons_and_the_concerns(reader) -> None:
    query = dict(CYPHER_EXAMPLES)[HEADLINE]
    llm = FakeListChatModel(
        responses=[
            query,
            "GCP offered credits [slack-infra-2023-03-10-007], but SOC2 compliance was a concern "
            "[slack-infra-2023-03-10-008]. The move was decided in April [slack-arch-2023-04-05-010].",
        ]
    )
    result = TemporalQAChain(llm, reader).ask(HEADLINE)

    assert result.retrieval == "generated"
    assert result.citations == [
        "slack-infra-2023-03-10-007",
        "slack-infra-2023-03-10-008",
        "slack-arch-2023-04-05-010",
    ]
    stamps = [fact.timestamp for fact in result.timeline]
    assert stamps == sorted(stamps) and {s.year for s in stamps} == {2023}
    assert all(fact.text for fact in result.timeline)


@live
@pytest.mark.parametrize(
    "question,source_id",
    [
        (HEADLINE, "slack-arch-2023-04-05-010"),
        ("Why did we choose Cloud SQL?", "slack-arch-2023-07-18-016"),
        ("Why did we reject MongoDB?", "slack-arch-2023-07-18-016"),
        ("Who wanted FastAPI over Flask?", "slack-backend-2023-04-19-011"),
        ("When did we pick Next.js?", "slack-arch-2023-11-02-021"),
        ("Why do we use Llama 3?", "slack-sec-2023-09-04-019"),
    ],
)
def test_live_fallback_finds_the_deciding_message(reader, question: str, source_id: str) -> None:
    from rag.fallback import fallback_cypher

    facts = build_timeline(reader.run(validate_cypher(fallback_cypher(question))))
    assert source_id in {fact.source_id for fact in facts}


@live
def test_live_loading_twice_changes_nothing(reader) -> None:
    from rag.config import RagSettings

    count = "MATCH ()-[r]->() RETURN count(r) AS n"
    before = reader.run(count)
    ingest.load_records(rule_records()[0], RagSettings.from_env())
    assert reader.run(count) == before
