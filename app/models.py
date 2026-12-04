from datetime import datetime
from sqlalchemy import func, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import JSONB

from app.db import Base


class LakeRow(Base):
    __tablename__ = "lakes"

    id: Mapped[int] = mapped_column(primary_key = True)
    name: Mapped[str] = mapped_column(unique=True)
    latitude: Mapped[float| None]
    longitude: Mapped[float| None]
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


class JobRow(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"))
    step: Mapped[str]
    status: Mapped[str] = mapped_column(server_default="queued")
    progress: Mapped[int] = mapped_column(server_default="0")
    done_steps: Mapped[int] = mapped_column(server_default="0")
    total_steps: Mapped[int] = mapped_column(server_default="0")
    step_label: Mapped[str | None]
    params: Mapped[dict | None] = mapped_column(JSONB)
    error: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    finished_at: Mapped[datetime | None]