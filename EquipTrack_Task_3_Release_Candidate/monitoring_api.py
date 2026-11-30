import hmac

from flask import Blueprint, current_app, request, session

from database import cancel_eligible_booking
from security import require_csrf


monitoring = Blueprint("monitoring", __name__, url_prefix="/monitoring")


def valid_bearer_token():
    header = request.headers.get("Authorization", "")
    parts = header.split()
    if len(parts) != 2 or parts[0] != "Bearer":
        return False
    expected = current_app.config.get("MONITORING_API_TOKEN", "")
    return bool(expected) and hmac.compare_digest(parts[1], expected)


@monitoring.get("/health")
def health():
    if not valid_bearer_token():
        return {"error": "authentication_required"}, 401, {"WWW-Authenticate": "Bearer"}
    return {"service": "EquipTrack", "status": "available"}


@monitoring.post("/booking/<booking_reference>/cancel")
def legacy_cancel(booking_reference):
    if session.get("role") != "Requester":
        return {"error": "access_denied"}, 403
    require_csrf()
    if not cancel_eligible_booking(booking_reference, session["user_id"]):
        return {"error": "action_unavailable"}, 409
    return {"reference": booking_reference, "status": "Cancelled"}
