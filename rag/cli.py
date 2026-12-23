"""Ask ChronoGraph from the terminal.

One question:   python -m rag.cli "Why did we move to GCP?"
Conversation:   python -m rag.cli --chat   (follow-ups keep context; type "reset" or "exit")
"""

from __future__ import annotations

import sys

from rag.chain import ChatSession, QAResult, TemporalQAChain
from rag.config import RagSettings
from rag.graph_client import Neo4jReader
from rag.llm import build_chat_model


def print_result(result: QAResult) -> None:
    if result.standalone_question and result.standalone_question != result.question:
        print(f"(Understood as: {result.standalone_question})\n")
    for attempt in result.attempts:
        if attempt.error:
            print(f"({attempt.strategy} query failed: {attempt.error})")
    how = f" ({result.retrieval})" if result.retrieval else ""
    print(f"Cypher{how}:\n{result.cypher}\n")
    if result.error:
        print(f"Error: {result.error}\n")
    print(result.answer)
    if result.citations:
        print("\nSources: " + ", ".join(result.citations))
    for source in result.sources:
        if source.text:
            print(f"  [{source.number}] {source.date} {source.source_id}: {source.text}")


def chat_loop(session: ChatSession, read=input) -> None:
    print('ChronoGraph chat. Ask a question; "reset" clears context, "exit" quits.')
    while True:
        try:
            question = read("\n> ").strip()
        except EOFError:
            break
        if not question:
            continue
        if question.lower() in {"exit", "quit"}:
            break
        if question.lower() == "reset":
            session.reset()
            print("Context cleared.")
            continue
        print()
        print_result(session.ask(question))


def main(argv: list[str]) -> int:
    chat = "--chat" in argv
    words = [arg for arg in argv if arg != "--chat"]
    if not chat and not words:
        print('Usage: python -m rag.cli "your question"   or   python -m rag.cli --chat')
        return 1
    settings = RagSettings.from_env()
    reader = Neo4jReader(settings)
    try:
        chain = TemporalQAChain(build_chat_model(settings), reader, settings.max_rows)
        if chat:
            chat_loop(ChatSession(chain))
        else:
            print_result(chain.ask(" ".join(words)))
    finally:
        reader.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
