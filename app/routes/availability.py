from datetime import date
from flask import Blueprint, render_template, request, jsonify
from flask_login import current_user
from app.extensions import db, csrf, limiter
from app.models import Venue, VenueAvailability, Booking
from app.utils.decorators import role_required
from app.services.availability_service import (
    AvailabilityError,
    AvailabilityConflictError,
    normalize_session,
    parse_event_date,
    check_venue_availability,
    get_month_calendar,
    block_date_slot,
    create_booking_atomic,
    update_booking_status_atomic,
)

availability_bp = Blueprint("availability", __name__)


def _check_venue_owner(venue: Venue) -> bool:
    return current_user.role == "admin" or venue.owner_id == current_user.id


def _serialize_slot(s: VenueAvailability) -> dict:
    return {
        "id": s.id,
        "venue_id": s.venue_id,
        "event_date": s.event_date.isoformat(),
        "session": s.session,
        "status": s.status,
        "note": s.note or "",
    }


def _serialize_booking(b: Booking) -> dict:
    return {
        "id": b.id,
        "venue_id": b.venue_id,
        "customer_id": b.customer_id,
        "customer_name": b.customer.full_name if hasattr(b, "customer") and b.customer else f"User #{b.customer_id}",
        "event_date": b.event_date.isoformat(),
        "session": b.session,
        "guest_count": b.guest_count,
        "total_amount": float(b.total_amount) if b.total_amount is not None else 0.0,
        "status": b.status,
        "notes": b.notes or "",
    }


# -------------------- Public Availability APIs --------------------

@availability_bp.route("/api/venues/<int:venue_id>/availability", methods=["GET"])
def api_check_availability(venue_id):
    venue = db.session.get(Venue, venue_id)
    if not venue:
        return jsonify({"error": "Venue not found."}), 404

    date_str = request.args.get("date", "")
    session_str = request.args.get("session", "full_day")
    guest_count = request.args.get("guests", type=int) or 0

    try:
        event_date = parse_event_date(date_str)
        session = normalize_session(session_str)
    except AvailabilityError as exc:
        return jsonify({"error": str(exc)}), 400

    result = check_venue_availability(venue, event_date, session, guest_count)
    return jsonify(result), 200


@availability_bp.route("/api/venues/<int:venue_id>/availability/calendar", methods=["GET"])
def api_availability_calendar(venue_id):
    venue = db.session.get(Venue, venue_id)
    if not venue:
        return jsonify({"error": "Venue not found."}), 404

    today = date.today()
    year = request.args.get("year", type=int) or today.year
    month = request.args.get("month", type=int) or today.month

    if not (2020 <= year <= 2100) or not (1 <= month <= 12):
        return jsonify({"error": "Invalid year or month."}), 400

    return jsonify(get_month_calendar(venue.id, year, month)), 200


# -------------------- Customer Booking APIs --------------------

@availability_bp.route("/api/bookings", methods=["POST"])
@role_required("customer")
@limiter.limit("10 per minute")
@csrf.exempt
def api_create_booking():
    data = request.get_json(silent=True) or {}
    venue_id = data.get("venue_id")
    venue = db.session.get(Venue, int(venue_id)) if venue_id else None
    if not venue:
        return jsonify({"error": "Venue not found."}), 404

    try:
        event_date = parse_event_date(data.get("event_date", ""))
        session = normalize_session(data.get("session", "full_day"))
        guest_count = int(data.get("guest_count") or 0)
        booking = create_booking_atomic(
            venue=venue,
            customer_id=current_user.id,
            event_date=event_date,
            session=session,
            guest_count=guest_count,
            notes=data.get("notes", ""),
        )
    except ValueError:
        return jsonify({"error": "Guest count must be a valid integer."}), 400
    except AvailabilityError as exc:
        return jsonify({"error": str(exc)}), 400
    except AvailabilityConflictError as exc:
        return jsonify({"error": str(exc)}), 409

    return jsonify({
        "message": "Booking request submitted and date slot reserved!",
        "booking": _serialize_booking(booking),
    }), 201


@availability_bp.route("/api/bookings/<int:booking_id>/cancel", methods=["PATCH"])
@role_required("customer", "owner", "admin")
@csrf.exempt
def api_cancel_booking(booking_id):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return jsonify({"error": "Booking not found."}), 404

    venue = db.session.get(Venue, booking.venue_id)
    allowed = (
        current_user.role == "admin"
        or booking.customer_id == current_user.id
        or (venue and venue.owner_id == current_user.id)
    )
    if not allowed:
        return jsonify({"error": "Forbidden"}), 403

    if booking.status in ("cancelled", "rejected"):
        return jsonify({"error": f"Booking is already {booking.status}."}), 400

    update_booking_status_atomic(booking, "cancelled")
    return jsonify({
        "message": "Booking cancelled and date slot released.",
        "booking": _serialize_booking(booking),
    }), 200


# -------------------- Owner Availability Management --------------------

@availability_bp.route("/owner/venues/<int:venue_id>/availability", methods=["GET"])
@role_required("owner", "admin")
def owner_availability_page(venue_id):
    venue = db.session.get(Venue, venue_id)
    if not venue:
        return "Venue not found", 404
    if not _check_venue_owner(venue):
        return "Forbidden", 403

    slots = (
        VenueAvailability.query.filter_by(venue_id=venue.id)
        .filter(VenueAvailability.event_date >= date.today())
        .order_by(VenueAvailability.event_date.asc(), VenueAvailability.session.asc())
        .all()
    )
    bookings = (
        Booking.query.filter_by(venue_id=venue.id)
        .order_by(Booking.event_date.asc())
        .all()
    )
    return render_template(
        "dashboard/availability.html",
        venue=venue,
        slots=slots,
        bookings=bookings,
    )


@availability_bp.route("/api/owner/venues/<int:venue_id>/availability", methods=["GET"])
@role_required("owner", "admin")
def api_owner_list_slots(venue_id):
    venue = db.session.get(Venue, venue_id)
    if not venue:
        return jsonify({"error": "Venue not found."}), 404
    if not _check_venue_owner(venue):
        return jsonify({"error": "Forbidden"}), 403

    slots = (
        VenueAvailability.query.filter_by(venue_id=venue.id)
        .order_by(VenueAvailability.event_date.asc(), VenueAvailability.session.asc())
        .all()
    )
    bookings = (
        Booking.query.filter_by(venue_id=venue.id)
        .order_by(Booking.event_date.asc())
        .all()
    )
    return jsonify({
        "slots": [_serialize_slot(s) for s in slots],
        "bookings": [_serialize_booking(b) for b in bookings],
    }), 200


@availability_bp.route("/api/owner/venues/<int:venue_id>/availability/block", methods=["POST"])
@role_required("owner", "admin")
@csrf.exempt
def api_owner_block_date(venue_id):
    venue = db.session.get(Venue, venue_id)
    if not venue:
        return jsonify({"error": "Venue not found."}), 404
    if not _check_venue_owner(venue):
        return jsonify({"error": "Forbidden"}), 403

    data = request.get_json(silent=True) or {}
    try:
        event_date = parse_event_date(data.get("event_date", ""))
        session = normalize_session(data.get("session", "full_day"))
        slot = block_date_slot(venue, event_date, session, data.get("note", ""))
    except AvailabilityError as exc:
        return jsonify({"error": str(exc)}), 400
    except AvailabilityConflictError as exc:
        return jsonify({"error": str(exc)}), 409

    return jsonify({"message": "Date slot blocked successfully.", "slot": _serialize_slot(slot)}), 201


@availability_bp.route("/api/owner/venues/<int:venue_id>/availability/<int:slot_id>", methods=["DELETE"])
@role_required("owner", "admin")
@csrf.exempt
def api_owner_unblock_date(venue_id, slot_id):
    venue = db.session.get(Venue, venue_id)
    if not venue:
        return jsonify({"error": "Venue not found."}), 404
    if not _check_venue_owner(venue):
        return jsonify({"error": "Forbidden"}), 403

    slot = VenueAvailability.query.filter_by(id=slot_id, venue_id=venue.id).first()
    if not slot:
        return jsonify({"error": "Availability slot not found."}), 404
    if slot.status == "booked":
        return jsonify({"error": "Cannot unblock a booked slot. Cancel or reject the booking instead."}), 409

    db.session.delete(slot)
    db.session.commit()
    return jsonify({"message": "Date slot unblocked."}), 200


@availability_bp.route("/api/owner/bookings/<int:booking_id>/status", methods=["PATCH"])
@role_required("owner", "admin")
@csrf.exempt
def api_owner_update_booking_status(booking_id):
    booking = db.session.get(Booking, booking_id)
    if not booking:
        return jsonify({"error": "Booking not found."}), 404

    venue = db.session.get(Venue, booking.venue_id)
    if not venue or not _check_venue_owner(venue):
        return jsonify({"error": "Forbidden"}), 403

    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").strip().lower()

    try:
        updated = update_booking_status_atomic(booking, new_status)
    except AvailabilityError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({
        "message": f"Booking marked as {updated.status}.",
        "booking": _serialize_booking(updated),
    }), 200