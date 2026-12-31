from datetime import datetime, timezone
from app.extensions import db


class Venue(db.Model):
    __tablename__ = "venues"
    __table_args__ = (
        db.Index("idx_venue_search", "city", "is_approved", "listing_tier"),
        db.Index("idx_venue_capacity", "min_guests", "max_guests"),
    )

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name = db.Column(db.String(180), nullable=False, index=True)
    slug = db.Column(db.String(200), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    city = db.Column(db.String(100), nullable=False, index=True)
    state = db.Column(db.String(100), nullable=False, default="Bihar")
    address = db.Column(db.String(350), nullable=False)
    pincode = db.Column(db.String(15), nullable=True)
    latitude = db.Column(db.Numeric(10, 7), nullable=True)
    longitude = db.Column(db.Numeric(10, 7), nullable=True)

    # Core capacity & specs
    venue_type = db.Column(
        db.Enum("indoor", "outdoor", "both", name="venue_type_enum"),
        nullable=False,
        default="both",
    )
    min_guests = db.Column(db.Integer, nullable=False, default=50)
    max_guests = db.Column(db.Integer, nullable=False, default=500)
    rooms_count = db.Column(db.Integer, nullable=False, default=0)
    parking_capacity = db.Column(db.Integer, nullable=False, default=0)
    has_ac = db.Column(db.Boolean, nullable=False, default=False)
    has_catering = db.Column(db.Boolean, nullable=False, default=True)
    has_decoration = db.Column(db.Boolean, nullable=False, default=True)

    # Contact
    contact_phone = db.Column(db.String(20), nullable=False)
    whatsapp_number = db.Column(db.String(20), nullable=True)
    contact_email = db.Column(db.String(150), nullable=True)

    # Marketplace visibility & approval
    listing_tier = db.Column(
        db.Enum("normal", "premium", "premium_plus", name="listing_tier_enum"),
        nullable=False,
        default="normal",
        index=True,
    )
    is_approved = db.Column(db.Boolean, nullable=False, default=False, index=True)
    is_featured = db.Column(db.Boolean, nullable=False, default=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    owner = db.relationship("User", back_populates="venues")
    images = db.relationship(
        "VenueImage", back_populates="venue", cascade="all, delete-orphan"
    )
    videos = db.relationship(
        "VenueVideo", back_populates="venue", cascade="all, delete-orphan"
    )
    pricing = db.relationship(
        "VenuePricing",
        back_populates="venue",
        uselist=False,
        cascade="all, delete-orphan",
    )
    facility_links = db.relationship(
        "VenueFacility", back_populates="venue", cascade="all, delete-orphan"
    )
    availability = db.relationship(
        "VenueAvailability", back_populates="venue", cascade="all, delete-orphan"
    )
    bookings = db.relationship("Booking", back_populates="venue", lazy="dynamic")
    inquiries = db.relationship("Inquiry", back_populates="venue", lazy="dynamic")
    reviews = db.relationship("Review", back_populates="venue", lazy="dynamic")
    saved_by = db.relationship(
        "SavedVenue", back_populates="venue", cascade="all, delete-orphan"
    )
    subscriptions = db.relationship("Subscription", back_populates="venue", lazy="dynamic")


class VenueImage(db.Model):
    __tablename__ = "venue_images"

    id = db.Column(db.Integer, primary_key=True)
    venue_id = db.Column(
        db.Integer, db.ForeignKey("venues.id", ondelete="CASCADE"), nullable=False, index=True
    )
    image_url = db.Column(db.String(500), nullable=False)
    public_id = db.Column(db.String(255), nullable=True)  # Cloudinary public_id
    caption = db.Column(db.String(200), nullable=True)
    is_cover = db.Column(db.Boolean, nullable=False, default=False)
    display_order = db.Column(db.Integer, nullable=False, default=0)

    venue = db.relationship("Venue", back_populates="images")


class VenueVideo(db.Model):
    __tablename__ = "venue_videos"

    id = db.Column(db.Integer, primary_key=True)
    venue_id = db.Column(
        db.Integer, db.ForeignKey("venues.id", ondelete="CASCADE"), nullable=False, index=True
    )
    video_url = db.Column(db.String(500), nullable=False)
    public_id = db.Column(db.String(255), nullable=True)
    title = db.Column(db.String(150), nullable=True)

    venue = db.relationship("Venue", back_populates="videos")


class Facility(db.Model):
    __tablename__ = "facilities"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    slug = db.Column(db.String(80), unique=True, nullable=False)
    icon_class = db.Column(db.String(80), nullable=True)  # Bootstrap icon class

    venue_links = db.relationship(
        "VenueFacility", back_populates="facility", cascade="all, delete-orphan"
    )


class VenueFacility(db.Model):
    __tablename__ = "venue_facilities"
    __table_args__ = (
        db.UniqueConstraint("venue_id", "facility_id", name="uq_venue_facility"),
    )

    id = db.Column(db.Integer, primary_key=True)
    venue_id = db.Column(
        db.Integer, db.ForeignKey("venues.id", ondelete="CASCADE"), nullable=False, index=True
    )
    facility_id = db.Column(
        db.Integer,
        db.ForeignKey("facilities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    venue = db.relationship("Venue", back_populates="facility_links")
    facility = db.relationship("Facility", back_populates="venue_links")


class VenuePricing(db.Model):
    __tablename__ = "venue_pricing"

    id = db.Column(db.Integer, primary_key=True)
    venue_id = db.Column(
        db.Integer,
        db.ForeignKey("venues.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    rental_price = db.Column(db.Numeric(12, 2), nullable=False, default=0.00)
    veg_plate_price = db.Column(db.Numeric(10, 2), nullable=False, default=0.00, index=True)
    nonveg_plate_price = db.Column(db.Numeric(10, 2), nullable=True)
    decoration_starting_price = db.Column(db.Numeric(10, 2), nullable=True)
    advance_percentage = db.Column(db.Integer, nullable=False, default=25)
    currency = db.Column(db.String(10), nullable=False, default="INR")

    venue = db.relationship("Venue", back_populates="pricing")

    def estimate_budget(self, guest_count: int, food_type: str = "veg") -> float:
        plate = (
            float(self.nonveg_plate_price)
            if food_type == "nonveg" and self.nonveg_plate_price
            else float(self.veg_plate_price)
        )
        return float(self.rental_price) + (guest_count * plate)


class SavedVenue(db.Model):
    __tablename__ = "saved_venues"
    __table_args__ = (
        db.UniqueConstraint("user_id", "venue_id", name="uq_user_saved_venue"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    venue_id = db.Column(
        db.Integer, db.ForeignKey("venues.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    user = db.relationship("User", back_populates="saved_venues")
    venue = db.relationship("Venue", back_populates="saved_by")


class Review(db.Model):
    __tablename__ = "reviews"
    __table_args__ = (
        db.CheckConstraint("rating >= 1 AND rating <= 5", name="ck_review_rating_range"),
    )

    id = db.Column(db.Integer, primary_key=True)
    venue_id = db.Column(
        db.Integer, db.ForeignKey("venues.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    venue = db.relationship("Venue", back_populates="reviews")
    user = db.relationship("User", back_populates="reviews")