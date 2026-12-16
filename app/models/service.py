
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class Service(Base):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    environment: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    base_url: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
