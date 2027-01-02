import calendar
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.models import Venue, VenueAvailability, Booking

VALID_SESSIONS = ("morning", "evening", "full_day")

# If someone requests/books a session, these existing sessions block it
SESSION_CONFLICTS = {
    "morning": ("morning", "full_day"),
    "evening": ("evening", "full_day"),
    "full_day": ("morning", "evening", "full_day"),
}

ACTIVE_BOOKING_STATUSES = ("pending", "confirmed")
BLOCKING_AVAILABILITY_STATUSES = ("booked", "blocked")


class AvailabilityError(Exception):
    """Raised for invalid availability input (HTTP 400)."""


class AvailabilityConflictError(Exception):
    """Raised when a requested date/session is already booked or blocked (HTTP 409)."""


def normalize_session(raw_session: str) -> str:
    session = (raw_session or "full_day").strip().lower()
    if session not in VALID_SESSIONS:
        raise AvailabilityError("Session must be 'morning', 'evening', or 'full_day'.")
    return session


def parse_event_date(date_str: str, allow_past: bool = False) -> date:
    if not date_str:
        raise AvailabilityError("Event date is required (YYYY-MM-DD).")
    try:
        parsed = datetime.strptime(date_str.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise AvailabilityError("Invalid date format. Use YYYY-MM-DD.")
    if not allow_past and parsed < date.today():
        raise AvailabilityError("Event date cannot be in the past.")
    return parsed


def estimate_venue_total(venue: Venue, guest_count: int) -> Decimal:
    if not venue.pricing:
        return Decimal("0.00")
    rental = Decimal(str(venue.pricing.rental_price or 0))
    veg_plate = Decimal(str(venue.pricing.veg_plate_price or 0))
    guests = max(int(guest_count or 0), 0)
    return rental + (veg_plate * guests)


def _find_conflicts(venue_id: int, event_date: date, session: str) -> list[dict]:
    conflict_sessions = SESSION_CONFLICTS[session]
    conflicts = []

    slots = VenueAvailability.query.filter(
        VenueAvailability.venue_id == venue_id,
        VenueAvailability.event_date == event_date,
        VenueAvailability.session.in_(conflict_sessions),
        VenueAvailability.status.in_(BLOCKING_AVAILABILITY_STATUSES),
    ).all()
    for s in slots:
        conflicts.append({
            "source": "availability",
            "session": s.session,
            "status": s.status,
            "note": s.note or "",
        })

    bookings = Booking.query.filter(
        Booking.venue_id == venue_id,
        Booking.event_date == event_date,
        Booking.session.in_(conflict_sessions),
        Booking.status.in_(ACTIVE_BOOKING_STATUSES),
    ).all()
    for b in bookings:
        if not any(c["session"] == b.session and c["status"] == "booked" for c in conflicts):
            conflicts.append({
                "source": "booking",
                "session": b.session,
                "status": b.status,
                "note": "Existing booking",
            })

    return conflicts


def _lock_venue_row(venue_id: int) -> Venue:
    """Serialize concurrent checks on the same venue in MySQL InnoDB (safe no-op on SQLite)."""
    return db.session.query(Venue).filter_by(id=venue_id).with_for_update().one()


def check_venue_availability(
    venue: Venue,
    event_date: date,
    session: str,
    guest_count: int = 0,
) -> dict:
    conflicts = _find_conflicts(venue.id, event_date, session)
    capacity_ok = True
    capacity_message = None

    if guest_count > 0:
        if guest_count > venue.max_guests:
            capacity_ok = False
            capacity_message = f"This venue accommodates up to {venue.max_guests} guests."
        elif guest_count < venue.min_guests:
            capacity_message = f"Minimum recommended guest count is {venue.min_guests}."

    available = venue.is_active and venue.is_approved and capacity_ok and len(conflicts) == 0

    if not (venue.is_active and venue.is_approved):
        reason = "This venue is not currently accepting bookings."
    elif not capacity_ok:
        reason = capacity_message
    elif conflicts:
        conflict_desc = ", ".join(f"{c['session'].replace('_', ' ')} ({c['status']})" for c in conflicts)
        reason = f"Unavailable due to conflict: {conflict_desc}."
    else:
        reason = "Available for your selected date and session!"

    estimated = float(estimate_venue_total(venue, guest_count)) if guest_count > 0 else float(estimate_venue_total(venue, 0))

    return {
        "venue_id": venue.id,
        "event_date": event_date.isoformat(),
        "session": session,
        "guest_count": guest_count,
        "available": available,
        "capacity_ok": capacity_ok,
        "capacity_message": capacity_message,
        "reason": reason,
        "conflicts": conflicts,
        "estimated_budget": estimated,
    }


def get_month_calendar(venue_id: int, year: int, month: int) -> dict:
    days_in_month = calendar.monthrange(year, month)[1]
    start_date = date(year, month, 1)
    end_date = date(year, month, days_in_month)
    today = date.today()

    day_map = {}
    for day in range(1, days_in_month + 1):
        d = date(year, month, day)
        day_map[d.isoformat()] = {
            "date": d.isoformat(),
            "day": day,
            "is_past": d < today,
            "morning": "available",
            "evening": "available",
            "status": "available",
        }

    def _apply_slot(d_str: str, session: str, status: str):
        entry = day_map.get(d_str)
        if not entry:
            return
        if session == "full_day":
            entry["morning"] = status
            entry["evening"] = status
        elif session in ("morning", "evening"):
            entry[session] = status

    slots = VenueAvailability.query.filter(
        VenueAvailability.venue_id == venue_id,
        VenueAvailability.event_date >= start_date,
        VenueAvailability.event_date <= end_date,
        VenueAvailability.status.in_(BLOCKING_AVAILABILITY_STATUSES),
    ).all()
    for s in slots:
        _apply_slot(s.event_date.isoformat(), s.session, s.status)

    bookings = Booking.query.filter(
        Booking.venue_id == venue_id,
        Booking.event_date >= start_date,
        Booking.event_date <= end_date,
        Booking.status.in_(ACTIVE_BOOKING_STATUSES),
    ).all()
    for b in bookings:
        _apply_slot(b.event_date.isoformat(), b.session, "booked")

    for entry in day_map.values():
        m, e = entry["morning"], entry["evening"]
        if m == "available" and e == "available":
            entry["status"] = "available"
        elif m != "available" and e != "available":
            entry["status"] = "unavailable"
        else:
            entry["status"] = "partial"

    return {
        "venue_id": venue_id,
        "year": year,
        "month": month,
        "month_name": calendar.month_name[month],
        "first_weekday": start_date.weekday(),  # 0=Mon .. 6=Sun
        "days": list(day_map.values()),
    }


def block_date_slot(venue: Venue, event_date: date, session: str, note: str = "") -> VenueAvailability:
    try:
        _lock_venue_row(venue.id)
        conflicts = _find_conflicts(venue.id, event_date, session)
        if conflicts:
            desc = ", ".join(f"{c['session'].replace('_', ' ')} ({c['status']})" for c in conflicts)
            raise AvailabilityConflictError(f"Cannot block date — already occupied by: {desc}.")

        slot = VenueAvailability(
            venue_id=venue.id,
            event_date=event_date,
            session=session,
            status="blocked",
            note=(note or "Blocked by owner").strip()[:255],
        )
        db.session.add(slot)
        db.session.commit()
        return slot
    except IntegrityError:
        db.session.rollback()
        raise AvailabilityConflictError("That date and session slot is already reserved or blocked.")
    except Exception:
        db.session.rollback()
        raise


def create_booking_atomic(
    venue: Venue,
    customer_id: int,
    event_date: date,
    session: str,
    guest_count: int,
    notes: str = "",
) -> Booking:
    if guest_count <= 0:
        raise AvailabilityError("Guest count must be greater than zero.")
    if guest_count > venue.max_guests:
        raise AvailabilityError(f"Guest count exceeds venue maximum ({venue.max_guests}).")
    if not (venue.is_active and venue.is_approved):
        raise AvailabilityConflictError("This venue is not currently accepting bookings.")

    try:
        _lock_venue_row(venue.id)
        conflicts = _find_conflicts(venue.id, event_date, session)
        if conflicts:
            desc = ", ".join(f"{c['session'].replace('_', ' ')} ({c['status']})" for c in conflicts)
            raise AvailabilityConflictError(f"Slot is no longer available ({desc}).")

        total_amount = estimate_venue_total(venue, guest_count)

        lock_slot = VenueAvailability(
            venue_id=venue.id,
            event_date=event_date,
            session=session,
            status="booked",
            note="Reserved via booking request",
        )
        booking = Booking(
            venue_id=venue.id,
            customer_id=customer_id,
            event_date=event_date,
            session=session,
            guest_count=guest_count,
            total_amount=total_amount,
            status="pending",
            notes=(notes or "").strip() or None,
        )
        db.session.add(lock_slot)
        db.session.add(booking)
        db.session.commit()
        return booking
    except IntegrityError:
        db.session.rollback()
        raise AvailabilityConflictError("Sorry, someone just booked or blocked that slot. Please pick another date.")
    except Exception:
        db.session.rollback()
        raise


def update_booking_status_atomic(booking: Booking, new_status: str) -> Booking:
    allowed = ("confirmed", "cancelled", "rejected")
    if new_status not in allowed:
        raise AvailabilityError("Status must be 'confirmed', 'cancelled', or 'rejected'.")

    try:
        _lock_venue_row(booking.venue_id)
        booking.status = new_status

        if new_status in ("cancelled", "rejected"):
            VenueAvailability.query.filter_by(
                venue_id=booking.venue_id,
                event_date=booking.event_date,
                session=booking.session,
                status="booked",
            ).delete()

        db.session.commit()
        return booking
    except Exception:
        db.session.rollback()
        raise