from flask import Blueprint, render_template, request, jsonify
from sqlalchemy import or_, case
from app.models import Venue, VenuePricing, Facility, VenueFacility

search_bp = Blueprint("search", __name__)


def _tier_rank_expr():
    return case(
        (Venue.listing_tier == "premium_plus", 3),
        (Venue.listing_tier == "premium", 2),
        else_=1,
    )


def _serialize_search_card(v: Venue, guests: int = 0) -> dict:
    cover = next((img.image_url for img in v.images if img.is_cover), None)
    if not cover and v.images:
        cover = v.images[0].image_url

    rental = float(v.pricing.rental_price) if v.pricing else 0.0
    veg_plate = float(v.pricing.veg_plate_price) if v.pricing else 0.0
    est_budget = rental + (guests * veg_plate) if guests > 0 else rental

    return {
        "id": v.id,
        "name": v.name,
        "slug": v.slug,
        "city": v.city,
        "state": v.state,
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
        "rental_price": rental,
        "veg_plate_price": veg_plate,
        "estimated_budget": est_budget,
        "facilities": [link.facility.slug for link in v.facility_links],
    }


# -------------------- Public HTML Pages --------------------

@search_bp.route("/", methods=["GET"])
@search_bp.route("/search", methods=["GET"])
def search_page():
    facilities = Facility.query.order_by(Facility.name.asc()).all()
    return render_template("search/index.html", facilities=facilities)


# -------------------- Dynamic Search & Filter API --------------------

@search_bp.route("/api/venues/search", methods=["GET"])
def api_search_venues():
    q = (request.args.get("q") or "").strip()
    city = (request.args.get("city") or "").strip()
    venue_type = (request.args.get("venue_type") or "").strip().lower()
    guests = request.args.get("guests", type=int) or 0
    min_budget = request.args.get("min_budget", type=float)
    max_budget = request.args.get("max_budget", type=float)
    has_ac = request.args.get("has_ac") == "true"
    has_catering = request.args.get("has_catering") == "true"
    has_decoration = request.args.get("has_decoration") == "true"
    min_parking = request.args.get("min_parking", type=int) or 0
    min_rooms = request.args.get("min_rooms", type=int) or 0
    facilities_param = (request.args.get("facilities") or "").strip()
    sort_by = (request.args.get("sort") or "featured").strip().lower()
    page = max(request.args.get("page", type=int) or 1, 1)
    per_page = min(max(request.args.get("per_page", type=int) or 9, 1), 30)

    query = (
        Venue.query.outerjoin(VenuePricing, Venue.id == VenuePricing.venue_id)
        .filter(Venue.is_approved.is_(True), Venue.is_active.is_(True))
    )

    if q:
        like_q = f"%{q}%"
        query = query.filter(or_(Venue.name.ilike(like_q), Venue.description.ilike(like_q)))

    if city:
        query = query.filter(Venue.city.ilike(f"%{city}%"))

    if venue_type in ("indoor", "outdoor", "both"):
        query = query.filter(Venue.venue_type == venue_type)

    if guests > 0:
        query = query.filter(Venue.max_guests >= guests)

    if has_ac:
        query = query.filter(Venue.has_ac.is_(True))
    if has_catering:
        query = query.filter(Venue.has_catering.is_(True))
    if has_decoration:
        query = query.filter(Venue.has_decoration.is_(True))
    if min_parking > 0:
        query = query.filter(Venue.parking_capacity >= min_parking)
    if min_rooms > 0:
        query = query.filter(Venue.rooms_count >= min_rooms)

    if facilities_param:
        slugs = [s.strip() for s in facilities_param.split(",") if s.strip()]
        for slug in slugs:
            fac_sub = (
                VenueFacility.query.join(Facility, Facility.id == VenueFacility.facility_id)
                .filter(VenueFacility.venue_id == Venue.id, Facility.slug == slug)
                .exists()
            )
            query = query.filter(fac_sub)

    # Budget filtering using estimated total when guests > 0, else rental price
    if guests > 0:
        est_expr = VenuePricing.rental_price + (guests * VenuePricing.veg_plate_price)
    else:
        est_expr = VenuePricing.rental_price

    if min_budget is not None:
        query = query.filter(est_expr >= min_budget)
    if max_budget is not None:
        query = query.filter(est_expr <= max_budget)

    # Sorting (always prioritize Premium+ / Premium on default)
    if sort_by == "price_asc":
        query = query.order_by(est_expr.asc(), _tier_rank_expr().desc())
    elif sort_by == "price_desc":
        query = query.order_by(est_expr.desc(), _tier_rank_expr().desc())
    elif sort_by == "capacity_desc":
        query = query.order_by(Venue.max_guests.desc(), _tier_rank_expr().desc())
    else:
        query = query.order_by(_tier_rank_expr().desc(), Venue.created_at.desc())

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "venues": [_serialize_search_card(v, guests=guests) for v in pagination.items],
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
            "has_next": pagination.has_next,
            "has_prev": pagination.has_prev,
        },
        "guests_used": guests,
    }), 200