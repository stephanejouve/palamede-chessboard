"""The administrators' journal (#362) : one JSON line per action, before it is done.

``admin_log.jsonl`` sits next to the registry, ``0600``. A line names the
administrator, the action, the account acted on and, for a token, its id ;
never a token, a digest nor an address. It is written and ``fsync``-ed
**before** the action : an action the journal cannot record is refused
(review Admin, #362 §4), so no administration goes unrecorded.
"""

from __future__ import annotations

import json
import logging
import os
from datetime import UTC, datetime
from pathlib import Path

from palamede_chessboard import _atomic
from palamede_chessboard.players import registry

log = logging.getLogger(__name__)

LOG_FILENAME = "admin_log.jsonl"
#: What an administrator may do from the page.
ACTIONS = frozenset({"disable", "enable", "delete", "revoke"})


def log_path(games_dir: Path) -> Path:
    return registry.registry_path(games_dir).with_name(LOG_FILENAME)


def record(games_dir: Path, *, admin: str, action: str, target: str, token_id: str = "") -> None:
    """Append one line, durably ; :class:`~.registry.RegistryError` if it cannot be written."""
    if action not in ACTIONS:
        raise registry.RegistryError(f"unknown administration action {action!r}")
    entry = {"at": datetime.now(UTC).isoformat(timespec="seconds"), "admin": admin}
    entry |= {"action": action, "target": target}
    if token_id:
        entry["token_id"] = token_id
    path = log_path(games_dir)
    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with _atomic.locked(path):
            fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
            try:
                os.write(fd, (json.dumps(entry, ensure_ascii=False) + "\n").encode("utf-8"))
                os.fsync(fd)
            finally:
                os.close(fd)
    except OSError as exc:
        log.warning("administration journal %s not writable (%s)", path, exc)
        raise registry.RegistryError("administration journal not writable") from exc


def entries(games_dir: Path) -> list[dict]:
    """Every line of the journal, oldest first ; ``[]`` if there is none."""
    try:
        lines = log_path(games_dir).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    except OSError as exc:
        log.warning("administration journal %s unreadable (%s)", log_path(games_dir), exc)
        raise registry.RegistryError("administration journal unreadable") from exc
    return [json.loads(line) for line in lines if line.strip()]
