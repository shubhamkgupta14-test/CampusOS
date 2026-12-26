import enum
import uuid

from sqlalchemy import JSON, Boolean, Column, Enum, ForeignKey, String, Table
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.shared.base_model import Base, TimestampMixin, UUIDPrimaryKeyMixin


class SchoolStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"


class School(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "schools"

    school_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    status: Mapped[SchoolStatus] = mapped_column(Enum(SchoolStatus), default=SchoolStatus.ACTIVE)
    bundle_code: Mapped[str] = mapped_column(ForeignKey("bundles.code"))
    theme_config: Mapped[dict] = mapped_column(JSON().with_variant(JSONB, "postgresql"), default=dict)


class Module(Base):
    __tablename__ = "modules"

    code: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    is_add_on: Mapped[bool] = mapped_column(Boolean, default=False)


class Bundle(Base):
    __tablename__ = "bundles"

    code: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    modules: Mapped[list[Module]] = relationship(secondary="bundle_modules", lazy="selectin")


bundle_modules = Table(
    "bundle_modules",
    Base.metadata,
    Column("bundle_code", ForeignKey("bundles.code", ondelete="CASCADE"), primary_key=True),
    Column("module_code", ForeignKey("modules.code", ondelete="CASCADE"), primary_key=True),
)


class SchoolModule(Base):
    __tablename__ = "school_modules"

    school_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schools.id", ondelete="CASCADE"), primary_key=True)
    module_code: Mapped[str] = mapped_column(ForeignKey("modules.code", ondelete="CASCADE"), primary_key=True)
