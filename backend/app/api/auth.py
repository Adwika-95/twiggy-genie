
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.dependencies import get_current_user
from app.schemas.auth import (
    CurrentUserResponse,
    ProfileUpdateRequest,
)
from app.database.dependencies import get_db
from app.models import User, UserProfile
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    AuthResponse,
)
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
):
    existing_user = db.scalar(
        select(User).where(User.email == str(payload.email))
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        )

    user = User(
        name=payload.name,
        email=str(payload.email),
        password_hash=hash_password(payload.password),
    )

    profile = UserProfile(
        diet=payload.diet,
        allergens=payload.allergens,
        city=payload.city,
        budget=payload.budget,
    )

    user.profile = profile
    db.add(user)

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Could not create account. Check whether the email is already registered.",
        )

    token = create_access_token(user.id)

    return AuthResponse(
        access_token=token,
        user=user,
    )


@router.post("/login", response_model=AuthResponse)
def login_user(
    payload: LoginRequest,
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(User).where(User.email == str(payload.email))
    )

    if not user or not verify_password(
        payload.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    token = create_access_token(user.id)

    return AuthResponse(
        access_token=token,
        user=user,
    )

@router.get("/me", response_model=CurrentUserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    return CurrentUserResponse(
        user=current_user,
        profile=current_user.profile,
    )


@router.patch("/me", response_model=CurrentUserResponse)
def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    updates = payload.model_dump(exclude_unset=True)

    for field, value in updates.items():
        setattr(current_user.profile, field, value)

    db.commit()
    db.refresh(current_user)

    return CurrentUserResponse(
        user=current_user,
        profile=current_user.profile,
    )
