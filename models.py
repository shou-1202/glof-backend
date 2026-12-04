from datetime import datetime
from sqlalchemy import func
from sqlalchemy.orm import Mapped, mapped_column

from db import Base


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
