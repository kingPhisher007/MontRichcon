from functools import wraps

from django.http import Http404

from .services import feature_enabled


def feature_required(key):
    """Block a plugin's pages (404) until the admin switches the plugin on."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not feature_enabled(key):
                raise Http404
            return view(request, *args, **kwargs)

        return wrapper

    return decorator
