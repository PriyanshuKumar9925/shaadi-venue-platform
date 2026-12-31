from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db, limiter, csrf
from app.models import User, AuditLog

auth_bp = Blueprint("auth", __name__)


def _log_action(user_id, action, details=None):
    log = AuditLog(
        user_id=user_id,
        action=action,
        target_type="user",
        target_id=user_id,
        ip_address=request.remote_addr,
        details=details or {},
    )
    db.session.add(log)


# -------------------- HTML Pages --------------------

@auth_bp.route("/login", methods=["GET"])
def login_page():
    if current_user.is_authenticated:
        return redirect(url_for("auth.profile_page"))
    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET"])
def register_page():
    if current_user.is_authenticated:
        return redirect(url_for("auth.profile_page"))
    return render_template("auth/register.html")


@auth_bp.route("/profile", methods=["GET"])
@login_required
def profile_page():
    return render_template("auth/profile.html", user=current_user)


# -------------------- REST API Endpoints --------------------

@auth_bp.route("/api/auth/register", methods=["POST"])
@limiter.limit("10 per minute")
@csrf.exempt
def api_register():
    data = request.get_json(silent=True) or request.form

    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    password = data.get("password") or ""
    role = (data.get("role") or "customer").strip().lower()

    if not full_name or not email or not password:
        return jsonify({"error": "Full name, email, and password are required."}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters long."}), 400
    if role not in ("customer", "owner"):
        return jsonify({"error": "Role must be 'customer' or 'owner'."}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "An account with this email already exists."}), 409

    user = User(full_name=full_name, email=email, phone=phone or None, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()
    _log_action(user.id, "user_registered", {"role": role})
    db.session.commit()

    login_user(user)
    return jsonify({"message": "Registration successful.", "user": user.to_dict()}), 201


@auth_bp.route("/api/auth/login", methods=["POST"])
@limiter.limit("15 per minute")
@csrf.exempt
def api_login():
    data = request.get_json(silent=True) or request.form

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    remember = bool(data.get("remember", False))

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "Invalid email or password."}), 401
    if not user.is_active:
        return jsonify({"error": "This account has been deactivated."}), 403

    login_user(user, remember=remember)
    _log_action(user.id, "user_login")
    db.session.commit()

    return jsonify({"message": "Login successful.", "user": user.to_dict()}), 200


@auth_bp.route("/api/auth/logout", methods=["POST"])
@login_required
@csrf.exempt
def api_logout():
    _log_action(current_user.id, "user_logout")
    db.session.commit()
    logout_user()
    return jsonify({"message": "Logged out successfully."}), 200


@auth_bp.route("/api/auth/profile", methods=["GET", "PUT", "PATCH"])
@login_required
@csrf.exempt
def api_profile():
    if request.method == "GET":
        return jsonify({"user": current_user.to_dict()}), 200

    data = request.get_json(silent=True) or {}
    if "full_name" in data and data["full_name"].strip():
        current_user.full_name = data["full_name"].strip()
    if "phone" in data:
        current_user.phone = (data["phone"] or "").strip() or None

    _log_action(current_user.id, "profile_updated")
    db.session.commit()
    return jsonify({"message": "Profile updated.", "user": current_user.to_dict()}), 200