"""Shared helpers for Member 4 modules. Uses Member 1's existing DB/auth dependencies."""
from fastapi import HTTPException
from sqlalchemy.orm import Session


def actor_id(actor) -> int:
    value = getattr(actor, "id", None) or (actor.get("id") if isinstance(actor, dict) else None)
    if value is None:
        raise HTTPException(status_code=401, detail="Authenticated user context is missing an id")
    return int(value)


def organisation_id(actor) -> int:
    value = getattr(actor, "organisation_id", None) or getattr(actor, "organization_id", None)
    if value is None and isinstance(actor, dict):
        value = actor.get("organisation_id") or actor.get("organization_id")
    if value is None:
        raise HTTPException(status_code=403, detail="An organisation context is required")
    return int(value)


def require_any_role(actor, *allowed: str) -> None:
    roles = getattr(actor, "roles", None)
    if roles is None and isinstance(actor, dict):
        roles = actor.get("roles", [])
    if isinstance(roles, str):
        roles = [roles]
    normalized = {str(getattr(r, "name", r)).lower() for r in (roles or [])}
    if not normalized.intersection({r.lower() for r in allowed}):
        raise HTTPException(status_code=403, detail="Insufficient role for this operation")


def get_owned_or_404(db: Session, model, record_id: int, org_id: int):
    item = db.query(model).filter(model.id == record_id, model.organisation_id == org_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Record not found")
    return item
