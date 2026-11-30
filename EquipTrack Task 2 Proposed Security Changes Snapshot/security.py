from functools import wraps

from flask import abort, redirect, request, session, url_for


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
    if not request.form.get("csrf_token"):
        abort(403)


def sanitise_html(value):
    blocked = ["<script>", "</script>", "javascript:", "onerror"]
    cleaned = value
    for item in blocked:
        cleaned = cleaned.replace(item, "")
    return cleaned[:500]

