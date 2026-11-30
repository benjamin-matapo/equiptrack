import os
import secrets
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, session, url_for

from database import (
    decide_pending_restricted_booking,
    get_booking,
    get_pending_restricted_bookings,
    get_user,
    get_user_bookings,
    list_equipment,
)
from security import login_required, privileged_required


BASE_DIR = Path(__file__).resolve().parent


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("EQUIPTRACK_SECRET_KEY") or secrets.token_hex(32),
        DATABASE=str(BASE_DIR / "data" / "equiptrack.db"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if test_config:
        app.config.update(test_config)

    @app.context_processor
    def template_values():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(16)
        return {"csrf_token": session["csrf_token"]}

    def require_csrf():
        supplied = request.form.get("csrf_token", "")
        expected = session.get("csrf_token", "")
        if not supplied or not expected or not secrets.compare_digest(supplied, expected):
            abort(403)

    @app.route("/")
    def home():
        return render_template("home.html")

    @app.route("/catalogue")
    def catalogue():
        return render_template("catalogue.html", equipment=list_equipment())

    @app.route("/signin", methods=["GET", "POST"])
    def signin():
        message = None
        if request.method == "POST":
            user = get_user(request.form.get("username", ""))
            if user and user["active"]:
                session.clear()
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["role"] = user["role"]
                return redirect(url_for("catalogue"))
            message = "Sign in was unsuccessful."
        return render_template("signin.html", message=message)

    @app.route("/preferences/mode", methods=["POST"])
    @login_required
    def change_mode():
        require_csrf()
        session["role"] = request.form.get("mode", session.get("role"))
        return redirect(url_for("catalogue"))

    @app.route("/signout")
    def signout():
        session.clear()
        return redirect(url_for("home"))

    @app.route("/booking/<booking_reference>")
    @login_required
    def booking_detail(booking_reference):
        booking = get_booking(booking_reference)
        if booking is None:
            abort(404)
        return render_template("booking_detail.html", booking=booking)

    @app.route("/account/bookings")
    @login_required
    def my_bookings():
        if session.get("role") != "Requester":
            abort(403)
        return render_template(
            "my_bookings.html",
            bookings=get_user_bookings(session["user_id"]),
        )

    @app.route("/operations/bookings/pending")
    @privileged_required
    def manager_queue():
        return render_template(
            "manager_queue.html",
            bookings=get_pending_restricted_bookings(),
        )

    @app.route("/operations/booking/<booking_reference>/decision", methods=["POST"])
    @privileged_required
    def booking_decision(booking_reference):
        require_csrf()
        decision = request.form.get("decision", "")
        if decision not in {"Approved", "Rejected"}:
            abort(400)
        if not decide_pending_restricted_booking(
            booking_reference,
            decision,
            session["user_id"],
        ):
            abort(409)
        return redirect(url_for("manager_queue"))

    @app.route("/health")
    def health():
        return {"service": "EquipTrack", "status": "available"}

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("error.html", title="Access denied", message="You do not have permission to perform this action."), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", title="Not found", message="The requested resource could not be found."), 404

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
