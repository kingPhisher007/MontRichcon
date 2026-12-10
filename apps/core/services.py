from decimal import Decimal, InvalidOperation

from django.core.exceptions import PermissionDenied

from apps.audit import service as audit

from .models import FeatureFlag, SiteSetting
from .registry import FEATURES_BY_KEY, SETTINGS_BY_KEY


class SettingError(ValueError):
    pass


def _convert(kind, raw):
    raw = str(raw).strip()
    if kind == "str":
        if not raw:
            raise SettingError("This cannot be empty.")
        return raw
    if kind == "int":
        if not raw.isdigit():
            raise SettingError("Enter a whole number, 0 or more.")
        return int(raw)
    if kind == "decimal":
        try:
            value = Decimal(raw)
        except InvalidOperation:
            raise SettingError("Enter a number such as 0.40.")
        if value < 0 or not value.is_finite():
            raise SettingError("Enter a number, 0 or more.")
        return value.quantize(Decimal("0.01"))
    raise SettingError("Unknown setting type.")


def get_setting(key):
    """The setting's current value, converted to its type (default if never changed)."""
    spec = SETTINGS_BY_KEY[key]
    row = SiteSetting.objects.filter(key=key).first()
    raw = row.value if row else spec["default"]
    try:
        return _convert(spec["type"], raw)
    except SettingError:
        return _convert(spec["type"], spec["default"])


def set_setting(actor, key, raw, request=None):
    if actor is None or not actor.is_admin:
        raise PermissionDenied
    spec = SETTINGS_BY_KEY[key]
    value = _convert(spec["type"], raw)
    old = get_setting(key)
    SiteSetting.objects.update_or_create(key=key, defaults={"value": str(value), "updated_by": actor})
    if old != value:
        audit.log(actor, "setting.changed", detail={"key": key, "old": str(old), "new": str(value)}, request=request)
    return value


def feature_enabled(key):
    return FeatureFlag.objects.filter(key=key, enabled=True).exists()


def set_feature(actor, key, enabled, request=None):
    if actor is None or not actor.is_admin:
        raise PermissionDenied
    if key not in FEATURES_BY_KEY:
        raise SettingError("Unknown plugin.")
    obj, _ = FeatureFlag.objects.get_or_create(key=key)
    if obj.enabled != enabled or obj.changed_by_id is None:
        obj.enabled, obj.changed_by = enabled, actor
        obj.save()
        audit.log(actor, "feature.enabled" if enabled else "feature.disabled", detail={"key": key}, request=request)
    return obj
