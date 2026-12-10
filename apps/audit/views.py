from django.core.paginator import Paginator
from django.shortcuts import render

from apps.accounts.decorators import permission_required

from .models import AuditLog


@permission_required("audit.view")
def audit_list(request):
    qs = AuditLog.objects.all()
    user = request.GET.get("user", "").strip()
    action = request.GET.get("action", "").strip()
    if user:
        qs = qs.filter(username__icontains=user)
    if action:
        qs = qs.filter(action__icontains=action)
    page = Paginator(qs, 50).get_page(request.GET.get("page"))
    return render(request, "audit/list.html", {"page": page, "user_q": user, "action_q": action})
