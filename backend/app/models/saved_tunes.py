from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    false,
    true,
)
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from app.db.base_class import Base


class SavedTune(Base):
    __tablename__ = "saved_tunes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("user_table.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = Column(String(120), nullable=False)

    # --- the recipe: enough to regenerate the exact same piece ---
    raga_key = Column(String(50), nullable=False)  # e.g. "mohanam"
    style = Column(String(30), nullable=False, default="kriti", server_default="kriti")
    tala = Column(String(30), nullable=False, default="adi", server_default="adi")
    cycles = Column(Integer, nullable=False, default=8, server_default="8")
    seed = Column(BigInteger, nullable=False)  # up to 2**32, too big for Integer
    temperature = Column(Float, nullable=False, default=1.0, server_default="1.0")
    generator_version = Column(
        String(20), nullable=False
    )  # old seeds break when this changes

    # --- how it was played (changing these never changes the notes) ---
    instrument = Column(
        String(30), nullable=False, default="flute", server_default="flute"
    )
    bpm = Column(Integer, nullable=False)
    sa = Column(Integer, nullable=False, default=60, server_default="60")
    drone = Column(Boolean, nullable=False, default=True, server_default=true())
    gamaka = Column(Boolean, nullable=False, default=True, server_default=true())

    is_favorite = Column(Boolean, nullable=False, default=False, server_default=false())

    # Optional: full composition JSON (Composition.to_dict()). Keeps the tune playable
    # forever, even after the generator algorithm changes.
    composition = Column(JSON, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    owner = relationship("User", back_populates="saved_tunes")

    __table_args__ = (Index("ix_saved_tunes_user_created", "user_id", "created_at"),)
