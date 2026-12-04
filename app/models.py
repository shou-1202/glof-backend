from datetime import datetime
from sqlalchemy import func, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class LakeRow(Base):
    __tablename__ = "lakes"

    id: Mapped[int] = mapped_column(primary_key = True)
    name: Mapped[str] = mapped_column(unique=True)
    latitude: Mapped[float| None]
    min_lon: Mapped[float | None]
    max_lon: Mapped[float | None]
    min_lat: Mapped[float | None]
    max_lat: Mapped[float | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class RunRow(Base):
    __tablename__ = "runs"

    id: Mapped[str] = mapped_column(primary_key=True)
    lake_id: Mapped[int] = mapped_column(ForeignKey("lakes.id"))
    parent_run_id: Mapped[str | None] = mapped_column(ForeignKey("runs.id"))
    status: Mapped[str] = mapped_column(server_default="created")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
