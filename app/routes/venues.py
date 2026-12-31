import re
from decimal import Decimal
from flask import Blueprint, render_template, request, jsonify
from flask_login import current_user
from app.extensions import db, csrf
from app.models import Venue, VenuePricing, VenueImage, Facility, VenueFacility
from app.utils.decorators import role_required
from app.services.media_service import upload_media

venues_bp = Blueprint("venues", __name__)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    base = slug or "venue"
    candidate = base
    counter = 1
    while Venue.query.filter_by(slug=candidate).first():
        candidate = f"{base}-{counter}"
        counter += 1
    return candidate


def _serialize_venue(v: Venue) -> dict:
    cover = next((img.image_url for img in v.images if img.is_cover), None)
    if not cover and v.images:
        cover = v.images[0].image_url
    return {
        "id": v.id,
        "owner_id": v.owner_id,
        "name": v.name,
        "slug": v.slug,
        "description": v.description,
        "city": v.city,
        "state": v.state,
        "address": v.address,
        "venue_type": v.venue_type,
        "min_guests": v.min_guests,
        "max_guests": v.max_guests,
        "rooms_count": v.rooms_count,
        "parking_capacity": v.parking_capacity,
        "has_ac": v.has_ac,
        "has_catering": v.has_catering,
        "has_decoration": v.has_decoration,
        "contact_phone": v.contact_phone,
        "whatsapp_number": v.whatsapp_number,
        "listing_tier": v.listing_tier,
        "is_approved": v.is_approved,
        "cover_image": cover,
        "pricing": {
            "rental_price": float(v.pricing.rental_price) if v.pricing else 0,
            "veg_plate_price": float(v.pricing.veg_plate_price) if v.pricing else 0,
            "nonveg_plate_price": (
                float(v.pricing.nonveg_plate_price)
                if v.pricing and v.pricing.nonveg_plate_price
                else None
            ),
        },
        "facilities": [link.facility.slug for link in v.facility_links],
    }


# -------------------- Owner HTML Pages --------------------

@venues_bp.route("/owner/venues/new", methods=["GET"])
@role_required("owner")
def new_venue_page():
    facilities = Facility.query.order_by(Facility.name.asc()).all()
    return render_template("dashboard/venue_form.html", venue=None, facilities=facilities, selected_slugs=set())


@venues_bp.route("/owner/venues/<int:venue_id>/edit", methods=["GET"])
@role_required("owner", "admin")
def edit_venue_page(venue_id):
    venue = db.session.get(Venue, venue_id)
    if not venue:
        return "Venue not found", 404
    if current_user.role == "owner" and venue.owner_id != current_user.id:
        return "Forbidden", 403
    facilities = Facility.query.order_by(Facility.name.asc()).all()
    selected_slugs = {link.facility.slug for link in venue.facility_links}
    return render_template(
        "dashboard/venue_form.html",
        venue=venue,
        facilities=facilities,
        selected_slugs=selected_slugs,
    )


# -------------------- Public Read APIs --------------------

@venues_bp.route("/api/facilities", methods=["GET"])
def api_list_facilities():
    items = Facility.query.order_by(Facility.name.asc()).all()
    return jsonify([
        {"id": f.id, "name": f.name, "slug": f.slug, "icon_class": f.icon_class}
        for f in items
    ]), 200


@venues_bp.route("/api/venues", methods=["GET"])
def api_list_venues():
    venues = (
        Venue.query.filter_by(is_approved=True, is_active=True)
        .order_by(Venue.created_at.desc())
        .all()
    )
    return jsonify({"venues": [_serialize_venue(v) for v in venues]}), 200


@venues_bp.route("/api/venues/<int:venue_id>", methods=["GET"])
def api_get_venue(venue_id):
    venue = db.session.get(Venue, venue_id)
    if not venue:
        return jsonify({"error": "Venue not found"}), 404
    return jsonify({"venue": _serialize_venue(venue)}), 200


# -------------------- Owner CRUD APIs --------------------

@venues_bp.route("/api/venues", methods=["POST"])
@role_required("owner")
@csrf.exempt
def api_create_venue():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    city = (data.get("city") or "").strip()
    address = (data.get("address") or "").strip()
    description = (data.get("description") or "").strip()
    contact_phone = (data.get("contact_phone") or "").strip()

    if not all([name, city, address, description, contact_phone]):
        return jsonify({"error": "Name, city, address, description, and contact phone are required."}), 400

    venue = Venue(
        owner_id=current_user.id,
        name=name,
        slug=_slugify(name),
        description=description,
        city=city,
        state=(data.get("state") or "Bihar").strip(),
        address=address,
        venue_type=data.get("venue_type", "both"),
        min_guests=int(data.get("min_guests") or 50),
        max_guests=int(data.get("max_guests") or 500),
        rooms_count=int(data.get("rooms_count") or 0),
        parking_capacity=int(data.get("parking_capacity") or 0),
        has_ac=bool(data.get("has_ac", False)),
        has_catering=bool(data.get("has_catering", True)),
        has_decoration=bool(data.get("has_decoration", True)),
        contact_phone=contact_phone,
        whatsapp_number=(data.get("whatsapp_number") or contact_phone).strip(),
        is_approved=False,
    )
    db.session.add(venue)
    db.session.flush()

    pricing = VenuePricing(
        venue_id=venue.id,
        rental_price=Decimal(str(data.get("rental_price") or 0)),
        veg_plate_price=Decimal(str(data.get("veg_plate_price") or 0)),
        nonveg_plate_price=(
            Decimal(str(data["nonveg_plate_price"]))
            if data.get("nonveg_plate_price")
            else None
        ),
    )
    db.session.add(pricing)

    for slug in data.get("facilities") or []:
        fac = Facility.query.filter_by(slug=slug).first()
        if fac:
            db.session.add(VenueFacility(venue_id=venue.id, facility_id=fac.id))

    db.session.commit()
    return jsonify({
        "message": "Venue created and submitted for admin approval.",
        "venue": _serialize_venue(venue),
    }), 201


@venues_bp.route("/api/venues/<int:venue_id>", methods=["PUT", "PATCH"])
@role_required("owner", "admin")
@csrf.exempt
def api_update_venue(venue_id):
    venue = db.session.get(Venue, venue_id)
    if not venue:
        return jsonify({"error": "Venue not found"}), 404
    if current_user.role == "owner" and venue.owner_id != current_user.id:
        return jsonify({"error": "Forbidden"}), 403

    data = request.get_json(silent=True) or {}
    for field in ("name", "description", "city", "state", "address", "venue_type", "contact_phone", "whatsapp_number"):
        if field in data and data[field] is not None:
            setattr(venue, field, str(data[field]).strip())

    for int_field in ("min_guests", "max_guests", "rooms_count", "parking_capacity"):
        if int_field in data:
            setattr(venue, int_field, int(data[int_field] or 0))

    for bool_field in ("has_ac", "has_catering", "has_decoration"):
        if bool_field in data:
            setattr(venue, bool_field, bool(data[bool_field]))

    if venue.pricing:
        if "rental_price" in data:
            venue.pricing.rental_price = Decimal(str(data["rental_price"] or 0))
        if "veg_plate_price" in data:
            venue.pricing.veg_plate_price = Decimal(str(data["veg_plate_price"] or 0))
        if "nonveg_plate_price" in data:
            val = data["nonveg_plate_price"]
            venue.pricing.nonveg_plate_price = Decimal(str(val)) if val not in (None, "") else None

    if "facilities" in data:
        VenueFacility.query.filter_by(venue_id=venue.id).delete()
        for slug in data["facilities"] or []:
            fac = Facility.query.filter_by(slug=slug).first()
            if fac:
                db.session.add(VenueFacility(venue_id=venue.id, facility_id=fac.id))

    db.session.commit()
    return jsonify({"message": "Venue updated.", "venue": _serialize_venue(venue)}), 200


@venues_bp.route("/api/venues/<int:venue_id>", methods=["DELETE"])
@role_required("owner", "admin")
@csrf.exempt
def api_delete_venue(venue_id):
    venue = db.session.get(Venue, venue_id)
    if not venue:
        return jsonify({"error": "Venue not found"}), 404
    if current_user.role == "owner" and venue.owner_id != current_user.id:
        return jsonify({"error": "Forbidden"}), 403

    db.session.delete(venue)
    db.session.commit()
    return jsonify({"message": "Venue deleted."}), 200


@venues_bp.route("/api/venues/<int:venue_id>/images", methods=["POST"])
@role_required("owner", "admin")
@csrf.exempt
def api_upload_venue_image(venue_id):
    venue = db.session.get(Venue, venue_id)
    if not venue:
        return jsonify({"error": "Venue not found"}), 404
    if current_user.role == "owner" and venue.owner_id != current_user.id:
        return jsonify({"error": "Forbidden"}), 403

    file = request.files.get("image")
    if not file:
        return jsonify({"error": "No image file provided."}), 400

    uploaded = upload_media(file, folder=f"royalvivah/venues/{venue.id}", resource_type="image")
    if not uploaded.get("url"):
        return jsonify({"error": uploaded.get("warning", "Upload failed.")}), 503

    is_cover = len(venue.images) == 0
    img = VenueImage(
        venue_id=venue.id,
        image_url=uploaded["url"],
        public_id=uploaded["public_id"],
        is_cover=is_cover,
    )
    db.session.add(img)
    db.session.commit()
    return jsonify({"message": "Image uploaded.", "image_url": img.image_url, "is_cover": img.is_cover}), 201