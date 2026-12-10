from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.services import has_perm_code, require_perm

from . import models, services
from .forms import FORMS
from .registry import BY_KEY, MASTERS


def guarded(attr):
    """Look up the master from the URL and check the permission it names (view/add/edit/deactivate).
    Plays the role of permission_required for views whose permission depends on which list is open."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, key, *args, **kwargs):
            master = BY_KEY.get(key)
            if master is None:
                raise Http404
            require_perm(request.user, getattr(master, attr))
            return view(request, master, *args, **kwargs)

        return login_required(wrapper)

    return decorator


def _cell(obj, attr):
    value = getattr(obj, attr)
    value = value() if callable(value) else value
    return value if value not in (None, "") else "-"


def _model(master):
    return getattr(models, master.model)


def _form_kwargs(request, master, instance=None):
    kw = {"user": request.user}
    if master.key == "product":
        kw["can_change_price"] = has_perm_code(request.user, "products.change_price")
    return kw


@guarded("view")
def master_list(request, master):
    qs = _model(master).objects.all()
    q = request.GET.get("q", "").strip()
    show_all = request.GET.get("show") == "all"
    if q:
        qs = qs.filter(name__icontains=q)
    everything = list(qs)
    active_n = sum(o.is_active for o in everything)
    items = everything if show_all else [o for o in everything if o.is_active]
    rows = [{"obj": o, "cells": [_cell(o, a) for _, a in master.columns]} for o in items]
    ctx = {
        "master": master, "rows": rows, "headers": [h for h, _ in master.columns], "q": q, "show_all": show_all,
        "active_n": active_n, "inactive_n": len(everything) - active_n,
        "can_add": has_perm_code(request.user, master.add),
        "can_edit": has_perm_code(request.user, master.edit),
        "can_toggle": has_perm_code(request.user, master.deactivate),
    }
    if master.key == "product":
        ctx.update(_product_chart(everything))
    return render(request, "masters/list.html", ctx)


def _product_chart(products):
    blocks = [p for p in products if p.kind == "finished" and p.is_active]
    priced = [p for p in blocks if p.selling_price is not None]
    top = max((p.selling_price for p in priced), default=None)
    bars = [{"p": p, "pct": round(float(p.selling_price / top) * 100) if top else 0} for p in priced]
    bars.sort(key=lambda b: b["p"].selling_price, reverse=True)
    return {"bars": bars, "unpriced": [p for p in blocks if p.selling_price is None]}


@guarded("add")
def master_add(request, master):
    Form = FORMS[master.model]
    form = Form(request.POST or None, **_form_kwargs(request, master))
    if request.method == "POST" and form.is_valid():
        obj = services.create(request.user, master, form, request=request)
        messages.success(request, f"{master.singular.capitalize()} {obj} added.")
        return redirect("master_list", key=master.key)
    return render(request, "masters/form.html", {"master": master, "form": form, "obj": None})


@guarded("edit")
def master_edit(request, master, pk):
    obj = get_object_or_404(_model(master), pk=pk)
    Form = FORMS[master.model]
    form = Form(request.POST or None, instance=obj, **_form_kwargs(request, master))
    if request.method == "POST" and form.is_valid():
        obj, changed = services.update(request.user, master, form, request=request)
        messages.success(request, f"{obj} saved." if changed else "Nothing changed.")
        return redirect("master_edit" if master.key == "customer" else "master_list", **(
            {"key": master.key, "pk": obj.pk} if master.key == "customer" else {"key": master.key}))
    ctx = {"master": master, "form": form, "obj": obj}
    if master.key == "customer":
        ctx["destinations"] = obj.destinations.all()
    return render(request, "masters/form.html", ctx)


@require_POST
@guarded("deactivate")
def master_toggle(request, master, pk):
    obj = get_object_or_404(_model(master), pk=pk)
    make_active = not obj.is_active
    services.set_active(request.user, master, obj, make_active, request=request)
    messages.success(request, f"{obj} {'reactivated' if make_active else 'deactivated'}.")
    return redirect("master_list", key=master.key)


@require_POST
@guarded("edit")
def destination_add(request, master, pk):
    if master.key != "customer":
        raise Http404
    customer = get_object_or_404(models.Customer, pk=pk)
    try:
        services.add_destination(request.user, customer, request.POST.get("label"), request=request)
        messages.success(request, "Destination added.")
    except services.DestinationError as exc:
        messages.error(request, str(exc))
    return redirect("master_edit", key="customer", pk=pk)


@require_POST
@guarded("edit")
def destination_remove(request, master, pk, dest_pk):
    if master.key != "customer":
        raise Http404
    dest = get_object_or_404(models.CustomerDestination, pk=dest_pk, customer_id=pk)
    services.remove_destination(request.user, dest, request=request)
    messages.success(request, "Destination removed.")
    return redirect("master_edit", key="customer", pk=pk)
