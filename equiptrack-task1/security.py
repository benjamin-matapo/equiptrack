from functools import wraps

from flask import abort, redirect, session, url_for


PRIVILEGED_ROLES = {"OperationsManager", "AccountAdministrator"}


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect(url_for("signin"))
        return view(*args, **kwargs)
    return wrapped


def privileged_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect(url_for("signin"))
        if session.get("role") not in PRIVILEGED_ROLES:
            abort(403)
        return view(*args, **kwargs)
    return wrapped
