from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import SetPasswordForm
from django.shortcuts import get_object_or_404, redirect, render

from apps.audit import service as audit

from . import services
from .decorators import admin_required
from .forms import UserCreateForm, UserProfileForm
from .models import User
from .permissions import GRANTABLE, ROLE_TEMPLATES, grouped_grantable


@admin_required
def user_list(request):
    users = list(User.objects.order_by("-is_superuser", "username"))
    total = len(GRANTABLE)
    for u in users:
        u.grant_n = u.grants.count()
        u.grant_pct = round(100 * u.grant_n / total) if total else 0
    return render(request, "accounts/user_list.html", {"users": users})


@admin_required
def user_create(request):
    form = UserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        audit.log(request.user, "user.created", target=user, request=request)
        messages.success(request, f"User {user.username} created. Now choose what they can do.")
        return redirect("user_edit", pk=user.pk)
    return render(request, "accounts/user_create.html", {"form": form})


def _parse_matrix(post):
    """Read the permission checkboxes. Returns (wanted, errors)."""
    wanted, errors = {}, []
    for perm in GRANTABLE:
        if not post.get(f"perm_{perm.code}"):
            continue
        uses = None
        if perm.limitable:
            raw = post.get(f"uses_{perm.code}", "").strip()
            if raw:
                if raw.isdigit():
                    uses = int(raw)
                else:
                    errors.append(f"{perm.label}: the use count must be a whole number.")
        wanted[perm.code] = uses
    return wanted, errors


@admin_required
def user_edit(request, pk):
    target = get_object_or_404(User, pk=pk)
    profile_form = UserProfileForm(instance=target)
    password_form = SetPasswordForm(target)

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "profile":
            profile_form = UserProfileForm(request.POST, instance=target)
            if profile_form.is_valid():
                if target == request.user and not profile_form.cleaned_data["is_active"]:
                    messages.error(request, "You cannot deactivate your own account.")
                else:
                    before = {f: getattr(User.objects.get(pk=pk), f) for f in profile_form.fields}
                    profile_form.save()
                    after = {f: getattr(target, f) for f in profile_form.fields}
                    audit.log(request.user, "user.updated", target=target,
                              detail=audit.diff(before, after), request=request)
                    messages.success(request, "Profile saved.")
                    return redirect("user_edit", pk=pk)

        elif action == "template":
            key = request.POST.get("template")
            if key in ROLE_TEMPLATES and not target.is_superuser:
                services.apply_template(request.user, target, key, request=request)
                messages.success(request, f"{ROLE_TEMPLATES[key]['label']} permissions added.")
            return redirect("user_edit", pk=pk)

        elif action == "permissions":
            wanted, errors = _parse_matrix(request.POST)
            if not errors:
                try:
                    services.set_permissions(request.user, target, wanted, request=request)
                except services.PermissionError_ as exc:
                    errors.append(str(exc))
            if errors:
                for e in errors:
                    messages.error(request, e)
            else:
                messages.success(request, "Permissions saved.")
                return redirect("user_edit", pk=pk)

        elif action == "password":
            password_form = SetPasswordForm(target, request.POST)
            if password_form.is_valid():
                password_form.save()
                audit.log(request.user, "user.password_reset", target=target, request=request)
                if target == request.user:
                    update_session_auth_hash(request, target)
                messages.success(request, "New password set.")
                return redirect("user_edit", pk=pk)

    grants = {g.code: g for g in target.grants.all()}
    groups = []
    for label, perms in grouped_grantable():
        rows = []
        for p in perms:
            g = grants.get(p.code)
            rows.append({"perm": p, "granted": g is not None, "uses_left": g.uses_left if g else None,
                         "used_up": g is not None and g.uses_left == 0})
        groups.append((label, rows))
    ctx = {
        "target": target, "profile_form": profile_form, "password_form": password_form,
        "groups": groups, "templates": [(k, v["label"]) for k, v in ROLE_TEMPLATES.items()],
    }
    return render(request, "accounts/user_edit.html", ctx)
