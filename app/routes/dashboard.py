from flask import Blueprint, render_template, jsonify, request
from flask_login import current_user
from app.extensions import db, csrf
from app.models import (
    User,
    Venue,
    Inquiry,
    Booking,
    SavedVenue,
    Subscription,
    Payment,
    ListingPlan,
)
from app.utils.decorators import role_required

dashboard_bp = Blueprint("dashboard", __name__)


# -------------------- Customer Portal --------------------

@dashboard_bp.route("/customer/dashboard", methods=["GET"])
@role_required("customer")
def customer_dashboard():
    saved = SavedVenue.query.filter_by(user_id=current_user.id).all()
    inquiries = (
        Inquiry.query.filter_by(customer_id=current_user.id)
        .order_by(Inquiry.created_at.desc())
        .all()
    )
    bookings = (
        Booking.query.filter_by(customer_id=current_user.id)
        .order_by(Booking.created_at.desc())
        .all()
    )
    return render_template(
        "dashboard/customer.html",
        saved_venues=saved,
        inquiries=inquiries,
        bookings=bookings,
    )


# -------------------- Venue Owner Portal --------------------

@dashboard_bp.route("/owner/dashboard", methods=["GET"])
@role_required("owner")
def owner_dashboard():
    venues = Venue.query.filter_by(owner_id=current_user.id).all()
    venue_ids = [v.id for v in venues]

    inquiries = []
    bookings = []
    if venue_ids:
        inquiries = (
            Inquiry.query.filter(Inquiry.venue_id.in_(venue_ids))
            .order_by(Inquiry.created_at.desc())
            .all()
        )
        bookings = (
            Booking.query.filter(Booking.venue_id.in_(venue_ids))
            .order_by(Booking.created_at.desc())
            .all()
        )

    active_subs = (
        Subscription.query.filter_by(user_id=current_user.id, status="active").all()
    )

    stats = {
        "total_venues": len(venues),
        "approved_venues": sum(1 for v in venues if v.is_approved),
        "total_inquiries": len(inquiries),
        "pending_inquiries": sum(1 for i in inquiries if i.status == "new"),
        "active_plans": len(active_subs),
    }

    return render_template(
        "dashboard/owner.html",
        venues=venues,
        inquiries=inquiries,
        bookings=bookings,
        stats=stats,
    )


# -------------------- Admin Portal --------------------

@dashboard_bp.route("/admin/dashboard", methods=["GET"])
@role_required("admin")
def admin_dashboard():
    stats = {
        "total_customers": User.query.filter_by(role="customer").count(),
        "total_owners": User.query.filter_by(role="owner").count(),
        "total_venues": Venue.query.count(),
        "pending_venues": Venue.query.filter_by(is_approved=False).count(),
        "total_inquiries": Inquiry.query.count(),
        "total_revenue": float(
            db.session.query(db.func.coalesce(db.func.sum(Payment.amount_inr), 0))
            .filter_by(status="paid")
            .scalar()
        ),
    }
    users = User.query.order_by(User.created_at.desc()).limit(50).all()
    venues = Venue.query.order_by(Venue.created_at.desc()).limit(50).all()
    plans = ListingPlan.query.order_by(ListingPlan.price_inr.asc()).all()
    inquiries = Inquiry.query.order_by(Inquiry.created_at.desc()).limit(25).all()

    return render_template(
        "dashboard/admin.html",
        stats=stats,
        users=users,
        venues=venues,
        plans=plans,
        inquiries=inquiries,
    )


# -------------------- Admin REST APIs --------------------

@dashboard_bp.route("/api/admin/venues/<int:venue_id>/approve", methods=["PATCH"])
@role_required("admin")
@csrf.exempt
def api_approve_venue(venue_id):
    venue = db.session.get(Venue, venue_id)
    if not venue:
        return jsonify({"error": "Venue not found"}), 404

    data = request.get_json(silent=True) or {}
    approve = bool(data.get("is_approved", True))
    venue.is_approved = approve
    db.session.commit()
    return jsonify(
        {
            "message": f"Venue {'approved' if approve else 'unapproved'} successfully.",
            "venue_id": venue.id,
            "is_approved": venue.is_approved,
        }
    ), 200


@dashboard_bp.route("/api/admin/users/<int:user_id>/toggle-active", methods=["PATCH"])
@role_required("admin")
@csrf.exempt
def api_toggle_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    if user.id == current_user.id:
        return jsonify({"error": "You cannot deactivate your own admin account."}), 400

    user.is_active = not user.is_active
    db.session.commit()
    return jsonify(
        {
            "message": f"User {'activated' if user.is_active else 'deactivated'}.",
            "user_id": user.id,
            "is_active": user.is_active,
        }
    ), 200