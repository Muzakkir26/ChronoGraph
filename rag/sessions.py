"""Keeps one ChatSession per conversation id, so follow-ups work over HTTP.

The store is bounded: idle conversations expire after `ttl_seconds`, and when
more than `max_sessions` are open the least recently used one is dropped.
Each conversation has its own lock, so two requests for the same conversation
run one after the other and never interleave their memory updates.
"""

from __future__ import annotations

import re
import threading
import time
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Callable, Optional

from rag.chain import ChatSession, QAResult

CONVERSATION_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class InvalidConversationId(ValueError):
    pass


@dataclass
class _Entry:
    session: ChatSession
    last_used: float
    lock: threading.Lock = field(default_factory=threading.Lock)


class SessionStore:
    def __init__(
        self,
        session_factory: Callable[[], ChatSession],
        max_sessions: int = 200,
        ttl_seconds: float = 3600.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if max_sessions < 1:
            raise ValueError("max_sessions must be at least 1")
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        self._factory = session_factory
        self._max = max_sessions
        self._ttl = ttl_seconds
        self._clock = clock
        self._entries: "OrderedDict[str, _Entry]" = OrderedDict()
        self._lock = threading.Lock()

    def __len__(self) -> int:
        with self._lock:
            self._expire(self._clock())
            return len(self._entries)

    def __contains__(self, conversation_id: str) -> bool:
        with self._lock:
            self._expire(self._clock())
            return conversation_id in self._entries

    def _expire(self, now: float) -> None:
        stale = [cid for cid, e in self._entries.items() if now - e.last_used > self._ttl]
        for cid in stale:
            del self._entries[cid]

    def _entry(self, conversation_id: Optional[str]) -> tuple[str, _Entry]:
        if conversation_id is None:
            conversation_id = uuid.uuid4().hex
        elif not CONVERSATION_ID.match(conversation_id):
            raise InvalidConversationId(
                "conversation_id must be 1-64 letters, digits, '-' or '_'"
            )
        with self._lock:
            now = self._clock()
            self._expire(now)
            entry = self._entries.get(conversation_id)
            if entry is None:
                entry = _Entry(self._factory(), now)
                self._entries[conversation_id] = entry
                while len(self._entries) > self._max:
                    self._entries.popitem(last=False)
            else:
                entry.last_used = now
                self._entries.move_to_end(conversation_id)
            return conversation_id, entry

    def ask(self, question: str, conversation_id: Optional[str] = None) -> tuple[str, QAResult]:
        """Answer in the given conversation (a new one when the id is None)."""
        conversation_id, entry = self._entry(conversation_id)
        with entry.lock:
            result = entry.session.ask(question)
        entry.last_used = self._clock()
        return conversation_id, result

    def reset(self, conversation_id: str) -> bool:
        """Forget a conversation. Returns False when it was not open."""
        with self._lock:
            return self._entries.pop(conversation_id, None) is not None
