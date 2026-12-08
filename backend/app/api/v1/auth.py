from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.models import CandidateProfile, Integration, User
from app.schemas.schemas import ForgotPasswordRequest, TokenResponse, UserLogin, UserRegister
from app.services.helpers import log_activity

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    user = User(
        email=payload.email.lower(),
        hashed_password=get_password_hash(payload.password),
        full_name=payload.full_name.strip(),
        is_active=True,
    )
    db.add(user)
    db.flush()

    profile = CandidateProfile(
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        headline="B.Tech CSE Student | Aspiring Software & Data Engineer",
        preferred_roles=[],
        preferred_locations=[],
        work_mode_preference="Any",
        certifications=[],
        achievements=[],
    )
    db.add(profile)
    db.flush()

    for provider in ("github", "linkedin", "portfolio"):
        db.add(Integration(profile_id=profile.id, provider=provider, handle_or_url="", authorized=False))

    log_activity(db, profile.id, "Account Created", "Registered on AI CareerPilot")
    db.commit()
    db.refresh(user)

    token = create_access_token(str(user.id))
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(str(user.id))
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
    )


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user:
        return {"message": "If an account exists for this email, password recovery instructions are ready."}
    if payload.new_password:
        user.hashed_password = get_password_hash(payload.new_password)
        db.commit()
        return {"message": "Password updated successfully. You may now log in."}
    return {"message": "Account verified. Provide a new password to complete reset."}
