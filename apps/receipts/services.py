"""Receipt numbers and printing rules.

The first print of a receipt (or delivery note) is the original and uses `receipts.issue`; every later print is marked
DUPLICATE and uses `receipts.reprint`. Both can be limited-use permissions, so a count goes down at each print.
"""
from django.db import transaction

from apps.accounts.services import consume, has_perm_code, uses_left
from apps.audit import service as audit
from apps.core.services import get_setting

from .models import PrintLog, Receipt


class PrintError(ValueError):
    pass


def note_number(delivery):
    return f"DN-{delivery.pk:04d}"


def issue_for(payment):
    """Give a new payment its receipt. Call inside the transaction that creates the payment."""
    receipt = Receipt.objects.create(payment=payment, number=f"{get_setting('receipt_prefix')}-pending-{payment.pk}")
    receipt.number = f"{get_setting('receipt_prefix')}-{receipt.pk:05d}"
    receipt.save(update_fields=["number"])
    return receipt


def _why_not(actor, code):
    if not has_perm_code(actor, code):
        left = uses_left(actor, code)
        if left is not False and left == 0:  # False means never granted (and False == 0 in Python)
            return "Your uses of this permission have run out. Ask the admin to give you more."
        return "You are not allowed to do this."
    return "You cannot do this right now."


@transaction.atomic
def print_document(actor, kind, lock_obj, request=None):
    """Count one print and return its copy number (1 = original). `lock_obj` is the receipt or delivery whose row
    is locked so two people printing at once cannot both be the original."""
    type(lock_obj).objects.select_for_update().get(pk=lock_obj.pk)
    if lock_obj.is_void:
        raise PrintError("This receipt is void. Its payment was cancelled." if kind == PrintLog.RECEIPT
                         else "This delivery was voided, so no delivery note can be printed.")
    done = PrintLog.objects.filter(kind=kind, object_id=lock_obj.pk).count()
    code = "receipts.issue" if done == 0 else "receipts.reprint"
    if not consume(actor, code, request=request, target=lock_obj):
        raise PrintError(_why_not(actor, code))
    PrintLog.objects.create(kind=kind, object_id=lock_obj.pk, copy_no=done + 1, printed_by=actor)
    audit.log(actor, "document.printed", target=lock_obj, detail={"kind": kind, "copy": done + 1}, request=request)
    return done + 1


def can_print(actor, kind, obj_id):
    """For button labels: (allowed, label, left)."""
    done = PrintLog.objects.filter(kind=kind, object_id=obj_id).count()
    code = "receipts.issue" if done == 0 else "receipts.reprint"
    return has_perm_code(actor, code), ("Print" if done == 0 else "Print duplicate"), uses_left(actor, code)
