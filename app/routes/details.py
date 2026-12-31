import os
from urllib.parse import quote
from flask import Blueprint, render_template, request, jsonify, abort
from app.extensions import db
from app.models import Venue

details_bp = Blueprint("details", __name__)


def _serialize_compare_venue(v: Venue) -> dict:
    cover = next((img.image_url for img in v.images if img.is_cover), None)
    if not cover and v.images:
        cover = v.images[0].image_url

    return {
        "id": v.id,
        "name": v.name,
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
        "listing_tier": v.listing_tier,
        "cover_image": cover,
        "rental_price": float(v.pricing.rental_price) if v.pricing else 0.0,
        "veg_plate_price": float(v.pricing.veg_plate_price) if v.pricing else 0.0,
        "nonveg_plate_price": (
            float(v.pricing.nonveg_plate_price)
            if v.pricing and v.pricing.nonveg_plate_price
            else None
        ),
        "facilities": [link.facility.name for link in v.facility_links],
    }


@details_bp.route("/venues/<int:venue_id>", methods=["GET"])
def venue_detail_page(venue_id):
    venue = db.session.get(Venue, venue_id)
    if not venue:
        abort(404)

    # Clean WhatsApp number (digits only)
    wa_digits = "".join(ch for ch in (venue.whatsapp_number or venue.contact_phone or "") if ch.isdigit())
    wa_text = quote(f"Hi, I am interested in booking {venue.name} in {venue.city}. Is it available?")
    whatsapp_url = f"https://wa.me/{wa_digits}?text={wa_text}" if wa_digits else None

    maps_query = quote(f"{venue.name}, {venue.address}, {venue.city}, {venue.state}")
    maps_api_key = os.getenv("GOOGLE_MAPS_API_KEY") or ""

    return render_template(
        "venues/detail.html",
        venue=venue,
        whatsapp_url=whatsapp_url,
        maps_query=maps_query,
        maps_api_key=maps_api_key,
    )


@details_bp.route("/compare", methods=["GET"])
def compare_page():
    return render_template("venues/compare.html")


@details_bp.route("/api/venues/compare", methods=["GET"])
def api_compare_venues():
    raw_ids = (request.args.get("ids") or "").strip()
    if not raw_ids:
        return jsonify({"venues": []}), 200

    try:
        venue_ids = [int(x.strip()) for x in raw_ids.split(",") if x.strip()][:4]
    except ValueError:
        return jsonify({"error": "Invalid venue IDs."}), 400

    if not venue_ids:
        return jsonify({"venues": []}), 200

    venues = Venue.query.filter(Venue.id.in_(venue_ids)).all()
    venue_map = {v.id: v for v in venues}
    ordered = [venue_map[i] for i in venue_ids if i in venue_map]

    return jsonify({"venues": [_serialize_compare_venue(v) for v in ordered]}), 200