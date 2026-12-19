"""Short conversation memory so follow-up questions keep their context.

A follow-up such as "And who argued against it?" means nothing to the Cypher
prompt on its own. Before generating Cypher, the chat session asks the LLM to
rewrite it as a standalone question ("Who argued against AWS?") using the last
few turns. Questions that already stand on their own skip that extra LLM call.
"""

from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass, field
from typing import Iterable

# Words that only make sense with an earlier turn to refer back to.
_REFERENCE_WORDS = {
    "it", "its", "it's", "they", "them", "their", "theirs", "that", "those",
    "this", "these", "he", "she", "him", "her", "his", "hers", "there", "then",
    "same", "former", "latter", "else", "also", "too",
}
_FOLLOW_UP_OPENERS = (
    "and ", "but ", "so ", "also ", "then ", "what about", "how about",
    "what else", "who else", "why so", "why not", "and why", "what happened next",
)
_WORD = re.compile(r"[a-z']+")
_ANSWER_PREVIEW_CHARS = 300


@dataclass(frozen=True)
class Turn:
    question: str
    standalone_question: str
    answer: str
    citations: tuple[str, ...] = ()


@dataclass
class ConversationMemory:
    """Keeps the most recent turns of one conversation, oldest first."""

    max_turns: int = 5
    _turns: deque = field(default_factory=deque, repr=False)

    def __post_init__(self) -> None:
        if self.max_turns < 1:
            raise ValueError("max_turns must be at least 1")
        self._turns = deque(self._turns, maxlen=self.max_turns)

    @property
    def turns(self) -> list[Turn]:
        return list(self._turns)

    def __len__(self) -> int:
        return len(self._turns)

    def add(
        self,
        question: str,
        standalone_question: str,
        answer: str,
        citations: Iterable[str] = (),
    ) -> None:
        self._turns.append(Turn(question, standalone_question, answer, tuple(citations)))

    def clear(self) -> None:
        self._turns.clear()

    def history_text(self) -> str:
        """Earlier turns as plain text for the condense prompt."""
        lines: list[str] = []
        for turn in self._turns:
            answer = " ".join(turn.answer.split())
            if len(answer) > _ANSWER_PREVIEW_CHARS:
                answer = answer[:_ANSWER_PREVIEW_CHARS].rstrip() + "…"
            lines.append(f"User: {turn.standalone_question}")
            lines.append(f"Assistant: {answer}")
        return "\n".join(lines)


def looks_like_follow_up(question: str) -> bool:
    """True when a question probably depends on an earlier turn."""
    text = " ".join(question.lower().split())
    if not text:
        return False
    if text.startswith(_FOLLOW_UP_OPENERS):
        return True
    words = _WORD.findall(text)
    if any(word in _REFERENCE_WORDS for word in words):
        return True
    # Very short questions like "Why?" or "When exactly?" lean on the last turn.
    return len(words) <= 2
