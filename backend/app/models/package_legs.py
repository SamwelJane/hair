import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.consolidation import Consolidation
    from app.models.packages import Package


class PackageConsolidationLeg(Base, UUIDPrimaryKeyMixin, CreatedAtMixin):
    """Immutable membership history for a parcel's ordered shipment legs."""

    __tablename__ = "package_consolidation_legs"
    __table_args__ = (
        UniqueConstraint("package_id", "sequence", name="uq_package_consolidation_legs_sequence"),
        UniqueConstraint("package_id", "consolidation_id", name="uq_package_consolidation_legs_consolidation"),
    )

    package_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("packages.id", ondelete="CASCADE"), nullable=False, index=True)
    consolidation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("consolidations.id", ondelete="CASCADE"), nullable=False, index=True)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    handling_mode: Mapped[str] = mapped_column(String(24), nullable=False, default="TRANSIT")

    package: Mapped["Package"] = relationship(back_populates="consolidation_legs")
    consolidation: Mapped["Consolidation"] = relationship()
