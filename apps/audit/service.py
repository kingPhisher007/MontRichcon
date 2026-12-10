"""The one place that writes audit records. Every module calls `log(...)`."""


def _client_ip(request):
    if request is None:
        return None
    return request.META.get("REMOTE_ADDR") or None


def log(actor, action, target=None, detail=None, request=None):
    """Record an action.

    actor:   the User who did it (or None for the system)
    action:  short code such as "user.created", "permission.granted", "login"
    target:  optional model instance the action was about
    detail:  optional dict of extra facts (old/new values, counts)
    """
    from .models import AuditLog

    username = ""
    if actor is not None and getattr(actor, "is_authenticated", False):
        username = actor.get_username()
    else:
        actor = None
    return AuditLog.objects.create(
        user=actor,
        username=username,
        action=action,
        target_type=target._meta.model_name if target is not None else "",
        target_id=str(target.pk) if target is not None and target.pk is not None else "",
        target_repr=str(target)[:200] if target is not None else "",
        detail=detail or {},
        ip_address=_client_ip(request),
    )


def diff(old, new):
    """Return {field: [old, new]} for the keys whose values differ."""
    return {k: [old.get(k), new.get(k)] for k in new if old.get(k) != new.get(k)}
