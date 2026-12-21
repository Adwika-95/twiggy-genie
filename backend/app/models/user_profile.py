
from decimal import Decimal

from sqlalchemy import (
    JSON,
    CheckConstraint,
    ForeignKey,
    Integer,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    __table_args__ = (
        CheckConstraint(
            "diet IN ('veg', 'nonveg', 'jain', 'eggetarian')",
            name="check_valid_diet",
        ),
        CheckConstraint(
            "budget >= 0",
            name="check_nonnegative_budget",
        ),
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )

    diet: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="veg",
    )

    allergens: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    city: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    budget: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        default=500,
    )

    delivery_address: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    latitude: Mapped[float | None] = mapped_column(
        nullable=True,
    )

    longitude: Mapped[float | None] = mapped_column(
        nullable=True,
    )

    user: Mapped["User"] = relationship(
        back_populates="profile",
    )
