from . import db


def seed_data():
    """Deployment-safe build: do not create default users or demo data."""
    db.session.commit()
