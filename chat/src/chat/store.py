"""The in-memory session store: bounded, with least-recently-used and idle dropping."""

import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass, field

from chat.session import Session

MAX_SESSIONS = 1000
MAX_TURNS = 30
IDLE_SECONDS = 60 * 60


class SessionFull(Exception):
    """The session has reached its turn cap."""


@dataclass
class Entry:
    session: Session = field(default_factory=Session)
    lock: threading.Lock = field(default_factory=threading.Lock)  # one request at a time per session
    turns: int = 0
    last_used: float = 0.0


class SessionStore:
    """Sessions by id. The clock is a parameter so tests need no sleeping."""

    def __init__(
        self,
        max_sessions: int = MAX_SESSIONS,
        max_turns: int = MAX_TURNS,
        idle_seconds: float = IDLE_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.max_sessions = max_sessions
        self.max_turns = max_turns
        self.idle_seconds = idle_seconds
        self._clock = clock
        self._entries: OrderedDict[str, Entry] = OrderedDict()
        self._lock = threading.Lock()

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)

    def get(self, session_id: str) -> Entry:
        """The entry of a session; a new or an expired id gets a fresh one."""
        with self._lock:
            now = self._clock()
            for stale in [key for key, entry in self._entries.items() if now - entry.last_used > self.idle_seconds]:
                del self._entries[stale]
            entry = self._entries.get(session_id)
            if entry is None:
                if len(self._entries) >= self.max_sessions:
                    self._entries.popitem(last=False)  # the one used longest ago
                entry = Entry()
                self._entries[session_id] = entry
            self._entries.move_to_end(session_id)
            entry.last_used = now
            return entry
