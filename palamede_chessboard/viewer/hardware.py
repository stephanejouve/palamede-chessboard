"""In-memory hardware status reported by the player's eBoard bridge (#147, #298, #396).

Lets the native Tablier app (macOS / Chessnut) tell the web viewer whether a
physical board is connected and aligned with the position displayed.

Privacy & limits :

* Keyed strictly by the authenticated token's ``player_id``.
* Zero PII : stores only ``source``, ``sync``, normalized board placement/FEN
  and a monotonic expiry timestamp. Never a MAC address, serial number,
  hostname or IP address.
* Automatic TTL expiration (:data:`DEFAULT_TTL_SECONDS`) : if the Tablier app
  closes without disconnecting, the viewer reverts cleanly to ``mouse``.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Literal

import chess

Source = Literal["chessnut", "chessconnect", "mouse"]
Sync = Literal["synced", "desynced", "disconnected"]

DEFAULT_TTL_SECONDS = 15.0
MAX_FEN_LEN = 128

_SOURCES = ("chessnut", "chessconnect", "mouse")
_SYNCS = ("synced", "desynced", "disconnected")


def normalize_fen(raw: str | None) -> str | None:
    """Validate a full FEN or piece-placement field ; ``ValueError`` if unreadable."""
    if raw is None:
        return None
    text = raw.strip()
    if not text:
        return None
    if len(text) > MAX_FEN_LEN:
        raise ValueError("FEN too long")
    if " " not in text:
        chess.BaseBoard(text)
        return text
    return chess.Board(text).fen()


def placement_of(fen: str | None) -> str | None:
    """Piece-placement field of ``fen``, or ``None`` when absent."""
    if not fen:
        return None
    return fen.strip().split(" ", 1)[0]


def placements_match(board_fen: str | None, expected_fen: str | None) -> bool | None:
    """``True`` if both placements match, ``False`` if they differ, ``None`` if unknown."""
    left = placement_of(board_fen)
    right = placement_of(expected_fen)
    if left is None or right is None:
        return None
    return left == right


@dataclass(frozen=True)
class HardwareEntry:
    source: Source
    sync: Sync
    fen: str | None
    expires_at: float


def default_status(ttl_seconds: float = DEFAULT_TTL_SECONDS) -> dict:
    """Fallback state when no eBoard is active or its TTL has expired."""
    return {
        "source": "mouse",
        "sync": "disconnected",
        "fen": None,
        "active": False,
        "ttl_seconds": int(ttl_seconds),
    }


class HardwareStatusStore:
    """Thread-safe in-memory store with per-player TTL expiration."""

    def __init__(self, ttl_seconds: float = DEFAULT_TTL_SECONDS) -> None:
        self._ttl = ttl_seconds
        self._lock = threading.Lock()
        self._entries: dict[str, HardwareEntry] = {}

    def _now(self) -> float:
        return time.monotonic()

    def update(
        self,
        player_id: str,
        *,
        source: Source,
        sync: Sync,
        fen: str | None = None,
        now: float | None = None,
    ) -> dict:
        if source not in _SOURCES:
            raise ValueError(f"Unsupported hardware source: {source!r}")
        if sync not in _SYNCS:
            raise ValueError(f"Unsupported sync state: {sync!r}")
        normalized = normalize_fen(fen)
        ts = self._now() if now is None else now
        with self._lock:
            if source == "mouse" or sync == "disconnected":
                self._entries.pop(player_id, None)
                return default_status(self._ttl)
            entry = HardwareEntry(
                source=source,
                sync=sync,
                fen=normalized,
                expires_at=ts + self._ttl,
            )
            self._entries[player_id] = entry
        return self._serialize(entry)

    def get(self, player_id: str, *, now: float | None = None) -> dict:
        ts = self._now() if now is None else now
        with self._lock:
            entry = self._entries.get(player_id)
            if entry is None:
                return default_status(self._ttl)
            if ts >= entry.expires_at:
                self._entries.pop(player_id, None)
                return default_status(self._ttl)
            return self._serialize(entry)

    def clear(self) -> None:
        """Drop all stored statuses (used by tests)."""
        with self._lock:
            self._entries.clear()

    def _serialize(self, entry: HardwareEntry) -> dict:
        return {
            "source": entry.source,
            "sync": entry.sync,
            "fen": entry.fen,
            "active": True,
            "ttl_seconds": int(self._ttl),
        }


STORE = HardwareStatusStore()
