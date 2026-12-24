
import secrets
import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.database.dependencies import get_db
from app.models import User, UserProfile
from app.schemas.evaluation import (
    EvalTokenRequest,
    EvalTokenResponse,
)

router = APIRouter(prefix="/eval", tags=["Evaluation"])


@router.post(
    "/token",
    response_model=EvalTokenResponse,
)
def create_evaluation_token(
    payload: EvalTokenRequest,
    db: Session = Depends(get_db),
):
    # Create a unique evaluation account for this request.
    unique_id = uuid.uuid4().hex

    user = User(
        name="Evaluation User",
        email=f"eval_{unique_id}@example.com",
        password_hash=hash_password(secrets.token_urlsafe(32)),
    )

    profile = UserProfile(
        diet=payload.diet,
        allergens=payload.allergens,
        city=payload.city,
        budget=payload.budget,
        delivery_address=f"Evaluation Test Address, {payload.city}",
    )

    user.profile = profile
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)

    return EvalTokenResponse(
        access_token=token,
        user_id=user.id,
        profile=payload,
    )
