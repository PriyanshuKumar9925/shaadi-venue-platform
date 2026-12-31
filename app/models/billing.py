from datetime import datetime, timezone
from app.extensions import db


class ListingPlan(db.Model):
    __tablename__ = "listing_plans"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(
        db.Enum("normal", "premium", "premium_plus", name="plan_code_enum"),
        unique=True,
        nullable=False,
    )
    name = db.Column(db.String(80), nullable=False)
    price_inr = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)
    duration_days = db.Column(db.Integer, nullable=False, default=30)
    description = db.Column(db.Text, nullable=True)
    is_featured_home = db.Column(db.Boolean, nullable=False, default=False)
    has_priority_ranking = db.Column(db.Boolean, nullable=False, default=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    subscriptions = db.relationship("Subscription", back_populates="plan", lazy="dynamic")


class Subscription(db.Model):
    __tablename__ = "subscriptions"
    __table_args__ = (
        db.Index("idx_sub_expiry", "status", "expires_at"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    venue_id = db.Column(
        db.Integer, db.ForeignKey("venues.id", ondelete="CASCADE"), nullable=False, index=True
    )
    plan_id = db.Column(
        db.Integer, db.ForeignKey("listing_plans.id"), nullable=False
    )
    status = db.Column(
        db.Enum("pending", "active", "expired", "cancelled", name="sub_status_enum"),
        nullable=False,
        default="pending",
    )
    starts_at = db.Column(db.DateTime, nullable=True)
    expires_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    user = db.relationship("User", back_populates="subscriptions")
    venue = db.relationship("Venue", back_populates="subscriptions")
    plan = db.relationship("ListingPlan", back_populates="subscriptions")
    payments = db.relationship("Payment", back_populates="subscription", lazy="dynamic")


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subscription_id = db.Column(
        db.Integer,
        db.ForeignKey("subscriptions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    razorpay_order_id = db.Column(db.String(100), unique=True, nullable=False)
    razorpay_payment_id = db.Column(db.String(100), unique=True, nullable=True)
    razorpay_signature = db.Column(db.String(255), nullable=True)
    amount_inr = db.Column(db.Numeric(10, 2), nullable=False)
    currency = db.Column(db.String(10), nullable=False, default="INR")
    status = db.Column(
        db.Enum("created", "paid", "failed", name="payment_status_enum"),
        nullable=False,
        default="created",
        index=True,
    )
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    user = db.relationship("User", back_populates="payments")
    subscription = db.relationship("Subscription", back_populates="payments")