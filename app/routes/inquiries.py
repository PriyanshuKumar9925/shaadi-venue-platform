import re
from datetime import date, datetime
from urllib.parse import quote
from flask import Blueprint, render_template, request, jsonify
from flask_login import current_user
from app.extensions import db, csrf, limiter
from app.models import Venue, Inquiry
from app.utils.decorators import role_required

inquiries_bp = Blueprint("inquiries", __name__)

VALID_STATUSES = ("new", "contacted", "converted", "closed")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_whatsapp_digits(raw_phone: str) -> str:
    digits = re.sub(r"\D", "", raw_phone or "")
    if len(digits) == 10:
        return f"91{digits}"
    return digits


def _build_whatsapp_url(raw_phone: str, text: str) -> str | None:
    digits = _normalize_whatsapp_digits(raw_phone)
    if len(digits) < 10:
        return None
    return f"https://wa.me/{digits}?text={quote(text)}"


def _serialize_inquiry(inq: Inquiry, venue: Venue | None = None) -> dict:
    v = venue or getattr(inq, "venue", None)
    reply_msg = (
        f"Hi {inq.full_name}, thank you for inquiring about "
        f"{v.name if v else 'our venue'} on Shaadi Venue."
    )
    return {
        "id": inq.id,
        "venue_id": inq.venue_id,
        "venue_name": v.name if v else f"Venue #{inq.venue_id}",
        "venue_city": v.city if v else "",
        "customer_id": inq.customer_id,
        "full_name": inq.full_name,
        "phone": inq.phone,
        "email": inq.email or "",
        "event_date": inq.event_date.isoformat() if inq.event_date else None,
        "guest_count": inq.guest_count,
        "message": inq.message,
        "status": inq.status,
        "created_at": inq.created_at.strftime("%Y-%m-%d %H:%M") if inq.created_at else "",
        "whatsapp_reply_url": _build_whatsapp_url(inq.phone, reply_msg),
    }


def _can_manage_venue(venue: Venue) -> bool:
    return current_user.role == "admin" or venue.owner_id == current_user.id


# -------------------- Public / Customer Inquiry APIs --------------------

@inquiries_bp.route("/api/inquiries", methods=["POST"])
@limiter.limit("10 per minute")
@csrf.exempt
def api_create_inquiry():
    customer_col_nullable = Inquiry.__table__.c.customer_id.nullable
    if not current_user.is_authenticated and not customer_col_nullable:
        return jsonify({"error": "Please log in as a customer to submit an inquiry."}), 401

    data = request.get_json(silent=True) or {}

    try:
        venue_id = int(data.get("venue_id") or 0)
    except (TypeError, ValueError):
        return jsonify({"error": "A valid venue ID is required."}), 400

    venue = db.session.get(Venue, venue_id)
    if not venue or not (venue.is_active and venue.is_approved):
        return jsonify({"error": "Venue not found or not currently accepting inquiries."}), 404

    full_name = (data.get("full_name") or "").strip()
    phone = (data.get("phone") or "").strip()
    email = (data.get("email") or "").strip()
    message = (data.get("message") or "").strip()
    raw_date = (data.get("event_date") or "").strip()
    raw_guests = data.get("guest_count")

    if not full_name or len(full_name) < 2:
        return jsonify({"error": "Please enter your full name."}), 400

    phone_digits = re.sub(r"\D", "", phone)
    if len(phone_digits) < 10 or len(phone_digits) > 15:
        return jsonify({"error": "Please enter a valid 10–15 digit phone number."}), 400

    if email and not EMAIL_PATTERN.match(email):
        return jsonify({"error": "Please enter a valid email address."}), 400

    if not message or len(message) < 5:
        return jsonify({"error": "Please include a short message (at least 5 characters)."}), 400

    event_date = None
    if raw_date:
        try:
            event_date = datetime.strptime(raw_date, "%Y-%m-%d").date()
        except ValueError:
            return jsonify({"error": "Invalid event date format. Use YYYY-MM-DD."}), 400
        if event_date < date.today():
            return jsonify({"error": "Event date cannot be in the past."}), 400

    guest_count = None
    if raw_guests not in (None, ""):
        try:
            guest_count = int(raw_guests)
        except (TypeError, ValueError):
            return jsonify({"error": "Guest count must be a valid number."}), 400
        if guest_count <= 0:
            return jsonify({"error": "Guest count must be greater than zero."}), 400

    inquiry = Inquiry(
        venue_id=venue.id,
        customer_id=current_user.id if current_user.is_authenticated else None,
        full_name=full_name[:120],
        phone=phone[:20],
        email=email[:120] or None,
        event_date=event_date,
        guest_count=guest_count,
        message=message[:2000],
        status="new",
    )
    db.session.add(inquiry)
    db.session.commit()

    # Build optional direct WhatsApp follow-up link to the venue owner
    wa_parts = [f"Hi, I submitted an inquiry on Shaadi Venue for {venue.name} ({venue.city})."]
    wa_parts.append(f"Name: {full_name}")
    if event_date:
        wa_parts.append(f"Event Date: {event_date.isoformat()}")
    if guest_count:
        wa_parts.append(f"Guests: {guest_count}")
    wa_parts.append(f"Message: {message}")
    venue_wa_url = _build_whatsapp_url(
        venue.whatsapp_number or venue.contact_phone or "",
        "\n".join(wa_parts),
    )

    return jsonify({
        "message": "Your inquiry has been sent to the venue owner!",
        "inquiry": _serialize_inquiry(inquiry, venue=venue),
        "whatsapp_url": venue_wa_url,
    }), 201


@inquiries_bp.route("/api/customer/inquiries", methods=["GET"])
@role_required("customer")
def api_customer_inquiries():
    items = (
        Inquiry.query.filter_by(customer_id=current_user.id)
        .order_by(Inquiry.created_at.desc())
        .all()
    )
    return jsonify({"inquiries": [_serialize_inquiry(i) for i in items]}), 200


# -------------------- Owner Lead Management Page & APIs --------------------

@inquiries_bp.route("/owner/inquiries", methods=["GET"])
@role_required("owner", "admin")
def owner_inquiries_page():
    status_filter = (request.args.get("status") or "").strip().lower()
    venue_filter = request.args.get("venue_id", type=int)

    if current_user.role == "admin":
        venues = Venue.query.order_by(Venue.name.asc()).all()
        base_query = Inquiry.query
    else:
        venues = Venue.query.filter_by(owner_id=current_user.id).order_by(Venue.name.asc()).all()
        venue_ids = [v.id for v in venues]
        base_query = Inquiry.query.filter(Inquiry.venue_id.in_(venue_ids)) if venue_ids else Inquiry.query.filter(False)

    all_leads = base_query.all()
    stats = {
        "total": len(all_leads),
        "new": sum(1 for i in all_leads if i.status == "new"),
        "contacted": sum(1 for i in all_leads if i.status == "contacted"),
        "converted": sum(1 for i in all_leads if i.status == "converted"),
        "closed": sum(1 for i in all_leads if i.status == "closed"),
    }

    filtered = base_query
    if status_filter in VALID_STATUSES:
        filtered = filtered.filter(Inquiry.status == status_filter)
    if venue_filter:
        filtered = filtered.filter(Inquiry.venue_id == venue_filter)

    rows = filtered.order_by(Inquiry.created_at.desc()).all()
    venue_map = {v.id: v for v in venues}
    serialized = [_serialize_inquiry(i, venue=venue_map.get(i.venue_id)) for i in rows]

    return render_template(
        "dashboard/inquiries.html",
        inquiries=serialized,
        venues=venues,
        stats=stats,
        status_filter=status_filter,
        venue_filter=venue_filter,
    )


@inquiries_bp.route("/api/owner/inquiries", methods=["GET"])
@role_required("owner", "admin")
def api_owner_list_inquiries():
    status_filter = (request.args.get("status") or "").strip().lower()
    venue_filter = request.args.get("venue_id", type=int)

    if current_user.role == "admin":
        query = Inquiry.query
    else:
        owner_venue_ids = [v.id for v in Venue.query.filter_by(owner_id=current_user.id).all()]
        if not owner_venue_ids:
            return jsonify({"inquiries": []}), 200
        query = Inquiry.query.filter(Inquiry.venue_id.in_(owner_venue_ids))

    if status_filter in VALID_STATUSES:
        query = query.filter(Inquiry.status == status_filter)
    if venue_filter:
        query = query.filter(Inquiry.venue_id == venue_filter)

    rows = query.order_by(Inquiry.created_at.desc()).all()
    return jsonify({"inquiries": [_serialize_inquiry(i) for i in rows]}), 200


@inquiries_bp.route("/api/owner/inquiries/<int:inquiry_id>/status", methods=["PATCH"])
@role_required("owner", "admin")
@csrf.exempt
def api_owner_update_inquiry_status(inquiry_id):
    inquiry = db.session.get(Inquiry, inquiry_id)
    if not inquiry:
        return jsonify({"error": "Inquiry not found."}), 404

    venue = db.session.get(Venue, inquiry.venue_id)
    if not venue or not _can_manage_venue(venue):
        return jsonify({"error": "Forbidden"}), 403

    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").strip().lower()
    if new_status not in VALID_STATUSES:
        return jsonify({"error": f"Status must be one of: {', '.join(VALID_STATUSES)}."}), 400

    inquiry.status = new_status
    db.session.commit()
    return jsonify({
        "message": f"Inquiry marked as {new_status}.",
        "inquiry": _serialize_inquiry(inquiry, venue=venue),
    }), 200


@inquiries_bp.route("/api/owner/inquiries/<int:inquiry_id>", methods=["DELETE"])
@role_required("owner", "admin")
@csrf.exempt
def api_owner_delete_inquiry(inquiry_id):
    inquiry = db.session.get(Inquiry, inquiry_id)
    if not inquiry:
        return jsonify({"error": "Inquiry not found."}), 404

    venue = db.session.get(Venue, inquiry.venue_id)
    if not venue or not _can_manage_venue(venue):
        return jsonify({"error": "Forbidden"}), 403

    db.session.delete(inquiry)
    db.session.commit()
    return jsonify({"message": "Inquiry deleted."}), 200