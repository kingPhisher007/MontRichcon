from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from . import service


@receiver(user_logged_in)
def _on_login(sender, request, user, **kwargs):
    service.log(user, "login", target=user, request=request)


@receiver(user_logged_out)
def _on_logout(sender, request, user, **kwargs):
    if user is not None:
        service.log(user, "logout", target=user, request=request)


@receiver(user_login_failed)
def _on_failed(sender, credentials, request=None, **kwargs):
    # Record the username that was tried, never the password.
    from .models import AuditLog

    AuditLog.objects.create(
        username=str(credentials.get("username", ""))[:150],
        action="login_failed",
        ip_address=request.META.get("REMOTE_ADDR") if request is not None else None,
    )
