from functools import wraps
import hmac

from flask import abort, current_app, redirect, request, session, url_for


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect(url_for("signin"))
        return view(*args, **kwargs)
    return wrapped


def role_required(required_role):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("user_id") is None:
                return redirect(url_for("signin"))
            if session.get("role") != required_role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def require_csrf():
    exempt_blueprints = current_app.config.get("CSRF_EXEMPT_BLUEPRINTS", set())
    if request.blueprint in exempt_blueprints:
        return
    supplied = request.form.get("csrf_token", "")
    expected = session.get("csrf_token", "")
    if not supplied or not expected or not hmac.compare_digest(supplied, expected):
        abort(403)


def sanitise_html(value):
    return value[:500]
