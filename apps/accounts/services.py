"""All permission logic lives here so no view can forget a rule."""
from django.core.exceptions import PermissionDenied
from django.db import transaction

from apps.audit import service as audit

from .models import UserPermission
from .permissions import BY_CODE, GRANTABLE, ROLE_TEMPLATES


class PermissionError_(ValueError):
    """Raised for an invalid grant (unknown code, admin-only code, bad use count)."""


# ---------- checking ----------

def has_perm_code(user, code):
    """True if `user` may do `code` right now."""
    if user is None or not getattr(user, "is_authenticated", False) or not user.is_active:
        return False
    if user.is_superuser:
        return True
    perm = BY_CODE.get(code)
    if perm is None or perm.admin_only:
        return False
    cache = getattr(user, "_perm_cache", None)
    if cache is None:
        cache = {g.code: g.is_usable for g in user.grants.all()}
        user._perm_cache = cache
    return cache.get(code, False)


def require_perm(user, code):
    if not has_perm_code(user, code):
        raise PermissionDenied


def uses_left(user, code):
    """None = unlimited (or admin), int = remaining uses, 0 = used up, False = not granted."""
    if user.is_superuser:
        return None
    g = user.grants.filter(code=code).first()
    return False if g is None else g.uses_left


@transaction.atomic
def consume(user, code, request=None, target=None):
    """Use one count of a limited-use permission. Returns True if allowed.

    Admins and permanent permissions are never counted down. The row is locked so two
    simultaneous uses cannot both take the last count.
    """
    if not has_perm_code(user, code):
        return False
    if user.is_superuser:
        return True
    grant = UserPermission.objects.select_for_update().filter(user=user, code=code).first()
    if grant is None:
        return False
    if grant.uses_left is None:
        return True
    if grant.uses_left <= 0:
        return False
    grant.uses_left -= 1
    grant.save(update_fields=["uses_left"])
    if hasattr(user, "_perm_cache"):
        del user._perm_cache
    audit.log(user, "permission.used", target=target or user,
              detail={"code": code, "uses_left": grant.uses_left}, request=request)
    return True


# ---------- granting ----------

def _validate(code, uses):
    perm = BY_CODE.get(code)
    if perm is None:
        raise PermissionError_(f"Unknown permission: {code}")
    if perm.admin_only:
        raise PermissionError_(f"{perm.label} can only be done by an admin.")
    if uses is not None:
        if not perm.limitable:
            raise PermissionError_(f"{perm.label} is permanent and cannot have a use count.")
        if not isinstance(uses, int) or uses < 1:
            raise PermissionError_("A use count must be a whole number of 1 or more.")
    return perm


def _require_admin(actor):
    if actor is None or not actor.is_admin:
        raise PermissionDenied


@transaction.atomic
def grant(actor, user, code, uses=None, request=None):
    """Grant (or re-grant, resetting the count) one permission."""
    _require_admin(actor)
    _validate(code, uses)
    obj, created = UserPermission.objects.update_or_create(
        user=user, code=code, defaults={"uses_left": uses, "granted_by": actor}
    )
    audit.log(actor, "permission.granted", target=user, detail={"code": code, "uses": uses}, request=request)
    _clear(user)
    return obj


@transaction.atomic
def revoke(actor, user, code, request=None):
    _require_admin(actor)
    deleted, _ = UserPermission.objects.filter(user=user, code=code).delete()
    if deleted:
        audit.log(actor, "permission.revoked", target=user, detail={"code": code}, request=request)
    _clear(user)
    return bool(deleted)


@transaction.atomic
def set_permissions(actor, user, wanted, request=None):
    """Make `user`'s permissions exactly `wanted`: {code: uses_or_None}.

    A grant whose use count is unchanged keeps its current remaining count; anything new or
    changed is (re)set. Missing codes are revoked. Validates everything before changing anything.
    """
    _require_admin(actor)
    if user.is_superuser:
        raise PermissionError_("Admins already have every permission.")
    current = {g.code: g for g in user.grants.all()}
    # A grant that is used up (0 left) and sent back as 0 is "unchanged": it stays used up.
    used_up = {c for c, g in current.items() if g.uses_left == 0 and wanted.get(c) == 0}
    for code, uses in wanted.items():
        if code not in used_up:
            _validate(code, uses)
    for code in list(current):
        if code not in wanted:
            revoke(actor, user, code, request=request)
    for code, uses in wanted.items():
        if code in used_up:
            continue
        g = current.get(code)
        if g is None:
            grant(actor, user, code, uses, request=request)
        elif g.uses_left != uses:
            # Unchanged "remaining" is treated as no change; the form sends the remaining count back.
            grant(actor, user, code, uses, request=request)
    _clear(user)


@transaction.atomic
def apply_template(actor, user, key, request=None):
    """Add a role template's permissions on top of what the user already has."""
    _require_admin(actor)
    tpl = ROLE_TEMPLATES[key]
    have = {g.code for g in user.grants.all()}
    allowed = {p.code for p in GRANTABLE}
    for code in tpl["codes"]:
        if code in allowed and code not in have:
            grant(actor, user, code, None, request=request)
    user.role_template = key
    user.save(update_fields=["role_template"])
    audit.log(actor, "permission.template_applied", target=user, detail={"template": key}, request=request)
    _clear(user)


def _clear(user):
    if hasattr(user, "_perm_cache"):
        del user._perm_cache
