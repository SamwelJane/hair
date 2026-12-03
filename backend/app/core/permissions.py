from collections.abc import Callable

from fastapi import Depends, HTTPException, status

from app.core.deps import _require_mfa, get_current_user
from app.models.enums import UserRole
from app.models.identity import User

# Operation-level permissions (spec section 38) rather than only role checks -
# lets a role's exact capabilities change without touching every endpoint
# that currently gates on it. ADMIN/STAFF get full operational access for the
# same reason they already have full access to every other operational area
# (order management, product management) - see ADMIN_ROLES' docstring in
# core/security.py.
_VN_WAREHOUSE_WRITE_PERMISSIONS = frozenset(
    {
        "packages.receive",
        "packages.qc",
        "packages.label",
        "external_shipments.create",
        "consolidation.create",
        "consolidation.close",
    }
)
_READ_PERMISSIONS = frozenset({"packages.read", "external_shipments.read"})
# Customs clearance is Kenya-side work, not Vietnam warehouse work - see
# docs/VNKE_ROADMAP.md Phase 7. consolidation.receive (confirming physical
# arrival in Kenya, and flagging an exception once a batch is in transit or
# has arrived) is shared with the VN warehouse role rather than being
# Kenya-exclusive: either side may be the first to learn of an arrival or a
# problem, whereas customs.update genuinely only makes sense as Kenya-side
# work. Found and fixed during the Phase 11 RBAC audit - see
# docs/VNKE_ROADMAP.md.
_COUNTRY_OPS_WRITE_PERMISSIONS = frozenset({"customs.update", "consolidation.receive", "delivery.complete", "payments.country_verify"})

ROLE_PERMISSIONS: dict[UserRole, frozenset[str]] = {
    UserRole.ADMIN: _VN_WAREHOUSE_WRITE_PERMISSIONS | _READ_PERMISSIONS | _COUNTRY_OPS_WRITE_PERMISSIONS | frozenset({"warehouse.manage"}),
    UserRole.STAFF: _VN_WAREHOUSE_WRITE_PERMISSIONS | _READ_PERMISSIONS | _COUNTRY_OPS_WRITE_PERMISSIONS | frozenset({"warehouse.manage"}),
    UserRole.WAREHOUSE: _VN_WAREHOUSE_WRITE_PERMISSIONS | _READ_PERMISSIONS | frozenset({"consolidation.receive"}),
    UserRole.KENYA_OPS: _READ_PERMISSIONS | _COUNTRY_OPS_WRITE_PERMISSIONS,
    UserRole.COUNTRY_REP: _READ_PERMISSIONS | _COUNTRY_OPS_WRITE_PERMISSIONS,
}


def effective_rep_country(user: User) -> str | None:
    """Returns the ISO-3166 alpha-2 country code this user is restricted to,
    or None if the user has global multi-corridor visibility."""
    if user.role in (UserRole.ADMIN, UserRole.STAFF, UserRole.WAREHOUSE):
        return None
    if user.role == UserRole.COUNTRY_REP:
        return (user.assigned_country_code or "KE").upper()
    if user.role == UserRole.KENYA_OPS:
        return (user.assigned_country_code or "KE").upper()
    return None


def require_permission(permission: str) -> Callable:
    async def _guard(user: User = Depends(get_current_user)) -> User:
        if permission not in ROLE_PERMISSIONS.get(user.role, frozenset()):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permission")
        _require_mfa(user)
        return user

    return _guard
