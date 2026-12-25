"""Database seed helper: creates default roles (admin, user, analyst)."""
from sqlalchemy.orm import Session

from app.models.entities import Role


DEFAULT_ROLES = [
    ("admin", "Full system administration, user management, and audit logs."),
    ("user", "Standard SaaS user managing own websites, tests, and analytics."),
    ("analyst", "Read-only analytics and SEO reporting specialist."),
]


def ensure_default_roles(db: Session) -> dict[str, Role]:
    roles: dict[str, Role] = {}
    for name, description in DEFAULT_ROLES:
        role = db.query(Role).filter(Role.name == name).first()
        if not role:
            role = Role(name=name, description=description)
            db.add(role)
            db.flush()
        roles[name] = role
    db.commit()
    return roles
