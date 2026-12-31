import sys
from pathlib import Path

# Ensure project root is on sys.path when executed directly
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app import create_app
from app.extensions import db
from app.models import ListingPlan, Facility


PLANS = [
    {
        "code": "normal",
        "name": "Normal",
        "price_inr": 0.00,
        "duration_days": 365,
        "description": "Basic venue listing visible in search results.",
        "is_featured_home": False,
        "has_priority_ranking": False,
    },
    {
        "code": "premium",
        "name": "Premium",
        "price_inr": 999.00,
        "duration_days": 30,
        "description": "Priority listing in search results with a verified Premium badge.",
        "is_featured_home": False,
        "has_priority_ranking": True,
    },
    {
        "code": "premium_plus",
        "name": "Premium+",
        "price_inr": 2999.00,
        "duration_days": 30,
        "description": "Featured homepage placement and maximum visibility across searches.",
        "is_featured_home": True,
        "has_priority_ranking": True,
    },
]

FACILITIES = [
    ("Parking", "parking", "bi-p-circle"),
    ("Air Conditioning (AC)", "ac", "bi-snow"),
    ("In-house Catering", "catering", "bi-egg-fried"),
    ("Decoration Available", "decoration", "bi-flower1"),
    ("Guest Rooms", "rooms", "bi-door-open"),
    ("Bridal Suite", "bridal-suite", "bi-gem"),
    ("Valet Parking", "valet-parking", "bi-car-front"),
    ("DJ & Sound System", "dj-sound", "bi-music-note-beamed"),
    ("Generator Backup", "power-backup", "bi-lightning-charge"),
    ("Wi-Fi", "wifi", "bi-wifi"),
    ("Outdoor Lawn", "outdoor-lawn", "bi-tree"),
    ("Alcohol Permitted", "alcohol-permitted", "bi-cup-straw"),
]


def seed():
    app = create_app()
    with app.app_context():
        # Seed listing plans
        for data in PLANS:
            existing = ListingPlan.query.filter_by(code=data["code"]).first()
            if not existing:
                db.session.add(ListingPlan(**data))
        # Seed facilities
        for name, slug, icon in FACILITIES:
            existing = Facility.query.filter_by(slug=slug).first()
            if not existing:
                db.session.add(Facility(name=name, slug=slug, icon_class=icon))

        db.session.commit()
        print("Seeded successfully:")
        print(f"  Listing plans: {ListingPlan.query.count()}")
        print(f"  Facilities:    {Facility.query.count()}")


if __name__ == "__main__":
    seed()