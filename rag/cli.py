"""Ask ChronoGraph a question from the terminal: python -m rag.cli "Why did we move to GCP?" """

from __future__ import annotations

import sys

from rag.chain import TemporalQAChain
from rag.config import RagSettings
from rag.graph_client import Neo4jReader
from rag.llm import build_chat_model


def main(argv: list[str]) -> int:
    if not argv:
        print('Usage: python -m rag.cli "your question"')
        return 1
    settings = RagSettings.from_env()
    reader = Neo4jReader(settings)
    try:
        chain = TemporalQAChain(build_chat_model(settings), reader, settings.max_rows)
        result = chain.ask(" ".join(argv))
    finally:
        reader.close()

    print(f"Cypher:\n{result.cypher}\n")
    if result.error:
        print(f"Error: {result.error}\n")
    print(result.answer)
    if result.citations:
        print("\nSources: " + ", ".join(result.citations))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
