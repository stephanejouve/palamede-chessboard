"""Routes of the administration (#362, PR 2) : accounts seen and acted on from the page.

Endpoints covered :

* ``GET /api/admin/players`` — every account without token digests, and
  whether a game names it (then it cannot be deleted, only disabled).
* ``POST /api/admin/players/{player_id}/disable`` — every token of the
  account revoked, the account marked (see :func:`~.registry.disable_player`).
* ``POST /api/admin/players/{player_id}/enable`` — the mark lifted ; a new
  token is issued apart.
* ``POST /api/admin/players/{player_id}/delete`` — an account no game names
  removed, its name free again (see :mod:`~.players.accounts`).
* ``POST /api/admin/players/{player_id}/tokens/{token_id}/revoke`` — one
  token of an account revoked.

Rules (design review Admin, owner's decisions of 21/11) :

* only an administrator's ``api`` or ``browser`` token is accepted, and
  only :func:`~.registry.is_admin` makes one : the flag is set by the
  operator's ``palamede-players admin``, no route sets it ; 403 otherwise ;
* every action asks again for the administrator's own ``recovery`` token
  in its body (``{"recovery": "plm_…"}``) : a stolen browser is not
  enough ; five wrong ones a minute per administrator, then 429 ;
* the actions answer only to this page (``Origin``), cookie or Bearer ;
* each action is written to the journal (:mod:`~.players.admin_log`)
  **before** it is done : one the journal cannot record is refused (503) ;
* an administrator neither disables nor deletes their own account (409).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from palamede_chessboard.players import accounts, admin_log, registry
from palamede_chessboard.players.signup import names_in_history
from palamede_chessboard.viewer import session
from palamede_chessboard.viewer.models import _games_dir
from palamede_chessboard.viewer.routers.players import (
    NO_SUCH_TOKEN,
    REGISTRY_UNREADABLE,
    _same_page,
    _token_use,
)

log = logging.getLogger(__name__)

NOT_ADMIN = "Réservé à l'administration"
PROOF_REQUIRED = "Jeton de récupération de l'administrateur requis pour cette action"
TOO_MANY_PROOFS = "Trop de jetons de récupération faux : réessayez dans une minute"
NOT_YOURSELF = "Pas sur votre propre compte : demandez à l'exploitant"
UNKNOWN_PLAYER = "Compte inconnu"
HAS_GAMES = "Ce compte figure dans des parties : désactivez-le plutôt"
#: Wrong recovery tokens per administrator.
WRONG_PROOFS = session.RateLimit(5, 60)


class Proof(BaseModel):
    """The administrator's own recovery token, asked again for each action."""

    recovery: str = Field(max_length=128)


def build_admin_router() -> APIRouter:
    """Return the ``admin`` ``APIRouter`` ready to mount on ``build_app``."""
    router = APIRouter(tags=["admin"])
    router.get("/api/admin/players")(list_accounts)
    router.post("/api/admin/players/{player_id}/disable")(_action("disable"))
    router.post("/api/admin/players/{player_id}/enable")(_action("enable"))
    router.post("/api/admin/players/{player_id}/delete")(_action("delete"))
    router.post("/api/admin/players/{player_id}/tokens/{token_id}/revoke")(revoke)
    return router


def list_accounts(request: Request, response: Response) -> dict:
    """Every account, without digests, and ``in_games`` for those a game names."""
    response.headers["Cache-Control"] = "no-store"
    admin = _admin(request)
    gdir = _games_dir()
    try:
        players = registry.list_players(gdir)
        named = names_in_history(gdir)
    except (registry.RegistryError, OSError) as exc:
        log.warning("/api/admin/players : registry or games unreadable (%s)", exc)
        raise HTTPException(503, REGISTRY_UNREADABLE) from exc
    for player in players:
        player["in_games"] = player["player_id"] in named
    return {"admin": admin, "players": players}


def _action(action: str) -> Callable[..., dict]:
    """The handler of ``action`` on a whole account."""

    def handler(player_id: str, payload: Proof, request: Request, response: Response) -> dict:
        response.headers["Cache-Control"] = "no-store"
        admin, gdir = _proven(request, payload)
        target = _target(gdir, player_id)
        if target == admin and action != "enable":
            raise HTTPException(409, NOT_YOURSELF)
        try:
            if action == "delete":
                accounts.delete_account(gdir, target, dry_run=True)
            admin_log.record(gdir, admin=admin, action=action, target=target)
            if action == "disable":
                registry.disable_player(gdir, target)
            elif action == "enable":
                registry.enable_player(gdir, target)
            else:
                accounts.delete_account(gdir, target)
        except accounts.AccountHasGames as exc:
            raise HTTPException(409, HAS_GAMES) from exc
        except (registry.RegistryError, OSError) as exc:
            log.warning("admin %s of %s refused : %s", action, target, exc)
            raise HTTPException(503, REGISTRY_UNREADABLE) from exc
        return {"admin": admin, "action": action, "target": target}

    handler.__name__ = f"admin_{action}"
    handler.__doc__ = f"``{action}`` an account ; the administrator's recovery token in the body."
    return handler


def revoke(
    player_id: str, token_id: str, payload: Proof, request: Request, response: Response
) -> dict:
    """Revoke one token of an account ; 404 for a token it does not have."""
    response.headers["Cache-Control"] = "no-store"
    admin, gdir = _proven(request, payload)
    target = _target(gdir, player_id)
    try:
        if not any(t["id"] == token_id for t in registry.tokens_of(gdir, target)):
            raise HTTPException(404, NO_SUCH_TOKEN)
        admin_log.record(gdir, admin=admin, action="revoke", target=target, token_id=token_id)
        registry.revoke_token(gdir, target, token_id)
    except registry.RegistryError as exc:
        log.warning("admin revoke of %s/%s refused : %s", target, token_id, exc)
        raise HTTPException(503, REGISTRY_UNREADABLE) from exc
    return {"admin": admin, "action": "revoke", "target": target, "token_id": token_id}


def _admin(request: Request) -> str:
    """The administrator behind the request's token ; 401, 403 or 503 otherwise."""
    use = _token_use(request)
    try:
        player = registry.load(_games_dir())["players"].get(use.player_id)
    except registry.RegistryError as exc:
        log.warning("registry unreadable (%s)", exc)
        raise HTTPException(503, REGISTRY_UNREADABLE) from exc
    if not registry.is_admin(player):
        raise HTTPException(403, NOT_ADMIN)
    return use.player_id


def _proven(request: Request, payload: Proof) -> tuple[str, Path]:
    """``(administrator, games dir)`` once the page and the recovery token are checked."""
    _same_page(request)
    admin = _admin(request)
    wait = WRONG_PROOFS.waiting(admin)
    if wait is not None:
        raise HTTPException(429, TOO_MANY_PROOFS, headers={"Retry-After": str(wait)})
    gdir = _games_dir()
    try:
        use = registry.verify(gdir, payload.recovery, frozenset({"recovery"}))
    except registry.RegistryError as exc:
        raise HTTPException(503, REGISTRY_UNREADABLE) from exc
    if use is None or use.player_id != admin:
        WRONG_PROOFS.retry_after(admin)
        raise HTTPException(403, PROOF_REQUIRED)
    return admin, gdir


def _target(gdir: Path, raw_id: str) -> str:
    """The account acted on, normalised ; 404 if the registry has none, 503 if unreadable."""
    try:
        target = registry.player_id_of(raw_id)
    except registry.RegistryError:
        raise HTTPException(404, UNKNOWN_PLAYER) from None
    try:
        known = target in registry.load(gdir)["players"]
    except registry.RegistryError as exc:
        raise HTTPException(503, REGISTRY_UNREADABLE) from exc
    if not known:
        raise HTTPException(404, UNKNOWN_PLAYER)
    return target
