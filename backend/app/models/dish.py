
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class Dish(Base):
    __tablename__ = "dishes"

    __table_args__ = (
        CheckConstraint(
            "veg_type IN ('veg', 'nonveg', 'egg')",
            name="check_valid_veg_type",
        ),
        CheckConstraint(
            "price >= 0",
            name="check_nonnegative_price",
        ),
        CheckConstraint(
            "prep_minutes >= 0",
            name="check_nonnegative_prep_time",
        ),
    )

    id: Mapped[str] = mapped_column(
        String(20),
        primary_key=True,
    )

    restaurant_id: Mapped[str] = mapped_column(
        ForeignKey("restaurants.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    veg_type: Mapped[str] = mapped_column(
        String(20),
        index=True,
        nullable=False,
    )

    jain_friendly: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    spice_level: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    allergens: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    prep_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    rating: Mapped[Decimal] = mapped_column(
        Numeric(3, 2),
        nullable=False,
    )

    restaurant: Mapped["Restaurant"] = relationship(
        back_populates="dishes",
    )
