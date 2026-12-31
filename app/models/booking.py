from datetime import datetime, timezone
from app.extensions import db


class VenueAvailability(db.Model):
    __tablename__ = "venue_availability"
    __table_args__ = (
        db.UniqueConstraint(
            "venue_id", "event_date", "session", name="uq_venue_date_session"
        ),
        db.Index("idx_avail_lookup", "venue_id", "event_date", "status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    venue_id = db.Column(
        db.Integer, db.ForeignKey("venues.id", ondelete="CASCADE"), nullable=False
    )
    event_date = db.Column(db.Date, nullable=False)
    session = db.Column(
        db.Enum("morning", "evening", "full_day", name="event_session_enum"),
        nullable=False,
        default="full_day",
    )
    status = db.Column(
        db.Enum("available", "booked", "blocked", "pending", name="avail_status_enum"),
        nullable=False,
        default="available",
    )
    notes = db.Column(db.String(255), nullable=True)

    venue = db.relationship("Venue", back_populates="availability")


class Booking(db.Model):
    __tablename__ = "bookings"
    __table_args__ = (
        db.Index("idx_booking_venue_date", "venue_id", "event_date", "status"),
    )

    id = db.Column(db.Integer, primary_key=True)
    venue_id = db.Column(
        db.Integer, db.ForeignKey("venues.id", ondelete="CASCADE"), nullable=False
    )
    customer_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    event_date = db.Column(db.Date, nullable=False)
    session = db.Column(
        db.Enum("morning", "evening", "full_day", name="booking_session_enum"),
        nullable=False,
        default="full_day",
    )
    function_type = db.Column(db.String(80), nullable=False, default="Wedding")
    guest_count = db.Column(db.Integer, nullable=False)
    estimated_amount = db.Column(db.Numeric(12, 2), nullable=True)
    status = db.Column(
        db.Enum("pending", "confirmed", "cancelled", name="booking_status_enum"),
        nullable=False,
        default="pending",
    )
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    venue = db.relationship("Venue", back_populates="bookings")
    customer = db.relationship("User", back_populates="bookings")


class Inquiry(db.Model):
    __tablename__ = "inquiries"

    id = db.Column(db.Integer, primary_key=True)
    venue_id = db.Column(
        db.Integer, db.ForeignKey("venues.id", ondelete="CASCADE"), nullable=False, index=True
    )
    customer_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    sender_name = db.Column(db.String(120), nullable=False)
    sender_phone = db.Column(db.String(20), nullable=False)
    sender_email = db.Column(db.String(150), nullable=True)
    event_date = db.Column(db.Date, nullable=True)
    function_type = db.Column(db.String(80), nullable=True)
    guest_count = db.Column(db.Integer, nullable=True)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(
        db.Enum("new", "contacted", "converted", "closed", name="inquiry_status_enum"),
        nullable=False,
        default="new",
        index=True,
    )
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    venue = db.relationship("Venue", back_populates="inquiries")
    customer = db.relationship("User", back_populates="inquiries")