import os
import secrets
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from config import load_profile

from database import (
    cancel_eligible_booking,
    create_fault,
    decide_pending_restricted_booking,
    equipment_report,
    get_assigned_faults,
    get_booking,
    get_pending_restricted_bookings,
    get_user,
    get_user_bookings,
    list_equipment,
)
from security import login_required, require_csrf, role_required, sanitise_html
from monitoring_api import monitoring


BASE_DIR = Path(__file__).resolve().parent


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=str(BASE_DIR / "data" / "equiptrack.db"),
        MONITORING_API_TOKEN=os.environ.get("EQUIPTRACK_MONITORING_TOKEN", "teaching-monitor-token"),
        CSRF_EXEMPT_BLUEPRINTS={"monitoring"},
    )
    app.config["EQUIPTRACK_PROFILE"] = load_profile(app)
    if test_config:
        app.config.update(test_config)
    app.register_blueprint(monitoring)

    @app.context_processor
    def template_values():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(16)
        return {"csrf_token": session["csrf_token"]}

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
            require_csrf()
            username = request.form.get("username", "")
            password = request.form.get("password", "")
            user = get_user(username)
            if user and user["active"] and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["role"] = user["role"]
                session.permanent = True
                return redirect(url_for("catalogue"))
            message = "Sign in was unsuccessful."
        return render_template("signin.html", message=message)

    @app.route("/signout", methods=["POST"])
    @login_required
    def signout():
        require_csrf()
        session.clear()
        return redirect(url_for("home"))

    @app.route("/booking/<booking_reference>")
    @login_required
    def booking_detail(booking_reference):
        booking = get_booking(booking_reference)
        if booking is None:
            abort(404)
        role = session.get("role")
        if role == "Requester":
            if booking["requester_id"] != session.get("user_id"):
                abort(404)
        elif role != "OperationsManager":
            abort(403)
        return render_template("booking_detail.html", booking=booking)

    @app.route("/account/bookings")
    @role_required("Requester")
    def my_bookings():
        return render_template("my_bookings.html", bookings=get_user_bookings(session["user_id"]))

    @app.post("/booking/<booking_reference>/cancel")
    @role_required("Requester")
    def cancel_booking(booking_reference):
        require_csrf()
        if not cancel_eligible_booking(booking_reference, session["user_id"]):
            abort(409)
        return redirect(url_for("my_bookings"))

    @app.route("/operations/bookings/pending")
    @role_required("OperationsManager")
    def manager_queue():
        return render_template("manager_queue.html", bookings=get_pending_restricted_bookings())

    @app.route("/operations/booking/<booking_reference>/decision", methods=["POST"])
    @role_required("OperationsManager")
    def booking_decision(booking_reference):
        require_csrf()
        decision = request.form.get("decision", "")
        if decision not in {"Approved", "Rejected"}:
            abort(400)
        if not decide_pending_restricted_booking(booking_reference, decision, session["user_id"]):
            abort(409)
        return redirect(url_for("manager_queue"))

    @app.route("/reports/equipment")
    @role_required("OperationsManager")
    def reports_equipment():
        category = request.args.get("category", "")
        location = request.args.get("location", "")
        sort_field = request.args.get("sort", "asset_code")
        return render_template(
            "equipment_report.html",
            equipment=equipment_report(category, location, sort_field),
            category=category,
            location=location,
            sort_field=sort_field,
        )

    @app.route("/faults/new", methods=["GET", "POST"])
    @role_required("Requester")
    def new_fault():
        message = None
        if request.method == "POST":
            require_csrf()
            description = sanitise_html(request.form.get("description", ""))
            if not description or not create_fault(
                session["user_id"], request.form.get("asset_code", ""), description
            ):
                message = "The fault report could not be submitted."
            else:
                return redirect(url_for("catalogue"))
        return render_template("new_fault.html", message=message, equipment=list_equipment())

    @app.route("/technician/faults")
    @role_required("Technician")
    def technician_faults():
        return render_template("technician_faults.html", faults=get_assigned_faults(session["user_id"]))

    @app.route("/health")
    def health():
        return {"service": "EquipTrack", "status": "available"}

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("error.html", title="Access denied", message="You do not have permission to perform this action."), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", title="Not found", message="The requested resource could not be found."), 404

    @app.errorhandler(409)
    def conflict(_error):
        return render_template("error.html", title="Action unavailable", message="The requested action is no longer available."), 409

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
