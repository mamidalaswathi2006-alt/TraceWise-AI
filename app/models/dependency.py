
from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class ServiceDependency(Base):
    __tablename__ = "service_dependencies"

    __table_args__ = (
        UniqueConstraint(
            "caller_service_id",
            "dependency_service_id",
            name="unique_service_dependency"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    caller_service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id"),
        nullable=False
    )

    dependency_service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id"),
        nullable=False
    )
