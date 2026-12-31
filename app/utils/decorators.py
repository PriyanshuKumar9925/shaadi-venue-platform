from functools import wraps
from flask import jsonify, request, redirect, url_for, flash
from flask_login import current_user


def role_required(*allowed_roles):
    """Restrict access to specific roles ('customer', 'owner', 'admin')."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Authentication required"}), 401
                flash("Please log in to continue.", "warning")
                return redirect(url_for("auth.login_page"))

            if current_user.role not in allowed_roles:
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Forbidden: insufficient permissions"}), 403
                flash("You do not have permission to access that page.", "danger")
                return redirect(url_for("auth.login_page"))

            return fn(*args, **kwargs)
        return wrapper
    return decorator