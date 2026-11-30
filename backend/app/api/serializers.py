from sqlalchemy.orm import Session

from app.models import StudentProfile, User
from app.services import access


def user_dict(user: User) -> dict:
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role, "school_id": user.school_id}


def student_summary(db: Session, profile: StudentProfile) -> dict:
    return {
        **user_dict(profile.user),
        "grade": profile.grade,
        "guardian_id": profile.guardian_id,
        "guardian_name": profile.guardian.name,
        "consent": access.has_consent(db, profile.user_id),
        "placement_status": profile.placement_status,
        "xp": profile.xp,  # Chispas
        "avatar": profile.avatar,
    }
