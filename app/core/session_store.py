from __future__ import annotations

from threading import Lock
from typing import Dict, Optional
from uuid import uuid4

from app.agents.state import DocPalState


class SessionStore:
    """
    Lightweight in-memory session store for DocPal.

    Persists graph state across API requests using session_id.
    Suitable for single-instance deployments.

    For distributed production systems, replace with Redis/DynamoDB.
    """

    def __init__(self):
        self._sessions: Dict[str, DocPalState] = {}
        self._lock = Lock()

    def create_session(self, state: DocPalState) -> str:
        session_id = str(uuid4())

        with self._lock:
            self._sessions[session_id] = state

        return session_id

    def get_session(self, session_id: str) -> Optional[DocPalState]:
        with self._lock:
            return self._sessions.get(session_id)

    def update_session(self, session_id: str, state: DocPalState) -> None:
        with self._lock:
            self._sessions[session_id] = state

    def delete_session(self, session_id: str) -> None:
        with self._lock:
            self._sessions.pop(session_id, None)

    def exists(self, session_id: str) -> bool:
        with self._lock:
            return session_id in self._sessions


# Global singleton
session_store = SessionStore()