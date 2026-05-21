import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class CitySlug(str, enum.Enum):
    MOSCOW = "moscow"
    SPB = "spb"
    VORONEZH = "voronezh"
    NIZHNY_NOVGOROD = "nizhny_novgorod"
    KAZAN = "kazan"
    SAMARA = "samara"
    UFA = "ufa"
    ROSTOV = "rostov"
    KRASNODAR = "krasnodar"
    PERM = "perm"
    VOLGOGRAD = "volgograd"
    SARATOV = "saratov"


class YogaStyle(str, enum.Enum):
    VINYASA = "vinyasa"
    HATHA = "hatha"
    ASHTANGA = "ashtanga"
    YIN = "yin"
    KUNDALINI = "kundalini"
    IYENGAR = "iyengar"
    POWER = "power"
    RESTORATIVE = "restorative"
    OTHER = "other"


class ClassLevel(str, enum.Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    ALL_LEVELS = "all_levels"
    UNKNOWN = "unknown"


class StudioStatus(str, enum.Enum):
    ACTIVE = "active"
    PENDING = "pending"
    INVALID = "invalid"
    CLOSED = "closed"


class City(Base):
    __tablename__ = "cities"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name_ru: Mapped[str] = mapped_column(String(128))
    # Bounding box: min_lat, min_lon, max_lat, max_lon
    bbox_min_lat: Mapped[float] = mapped_column(Float)
    bbox_min_lon: Mapped[float] = mapped_column(Float)
    bbox_max_lat: Mapped[float] = mapped_column(Float)
    bbox_max_lon: Mapped[float] = mapped_column(Float)
    center_lat: Mapped[float] = mapped_column(Float)
    center_lon: Mapped[float] = mapped_column(Float)

    studios: Mapped[list["Studio"]] = relationship(back_populates="city")


class Studio(Base):
    __tablename__ = "studios"
    __table_args__ = (
        UniqueConstraint("city_id", "slug", name="uq_studio_city_slug"),
        Index("ix_studio_city_status", "city_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id"), index=True)
    slug: Mapped[str] = mapped_column(String(256))
    name: Mapped[str] = mapped_column(String(512))
    address: Mapped[str] = mapped_column(String(1024))
    website_url: Mapped[str | None] = mapped_column(String(2048))
    phone: Mapped[str | None] = mapped_column(String(64))
    description: Mapped[str | None] = mapped_column(Text)
    lat: Mapped[float | None] = mapped_column(Float)
    lon: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(
        String(32), default=StudioStatus.PENDING.value, index=True
    )
    data_quality_score: Mapped[float] = mapped_column(Float, default=0.0)
    website_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    location_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    last_crawled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_schedule_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    crawl_source: Mapped[str | None] = mapped_column(String(128))
    external_id: Mapped[str | None] = mapped_column(String(256))

    city: Mapped["City"] = relationship(back_populates="studios")
    classes: Mapped[list["YogaClass"]] = relationship(
        back_populates="studio", cascade="all, delete-orphan"
    )
    crawl_logs: Mapped[list["CrawlLog"]] = relationship(back_populates="studio")


class YogaClass(Base):
    __tablename__ = "yoga_classes"
    __table_args__ = (
        UniqueConstraint(
            "studio_id",
            "starts_at",
            "title",
            name="uq_class_studio_time_title",
        ),
        Index("ix_class_studio_starts", "studio_id", "starts_at"),
        Index("ix_class_style_level", "style", "level"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    studio_id: Mapped[int] = mapped_column(ForeignKey("studios.id"), index=True)
    title: Mapped[str] = mapped_column(String(512))
    style: Mapped[str] = mapped_column(String(32), index=True)
    level: Mapped[str] = mapped_column(String(32), index=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    price_rub: Mapped[int | None] = mapped_column(Integer)
    instructor: Mapped[str | None] = mapped_column(String(256))
    is_drop_in: Mapped[bool] = mapped_column(Boolean, default=True)
    source_url: Mapped[str | None] = mapped_column(String(2048))
    scraped_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    is_valid: Mapped[bool] = mapped_column(Boolean, default=True)

    studio: Mapped["Studio"] = relationship(back_populates="classes")


class CrawlRun(Base):
    __tablename__ = "crawl_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    city_slug: Mapped[str] = mapped_column(String(32), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    studios_checked: Mapped[int] = mapped_column(Integer, default=0)
    studios_updated: Mapped[int] = mapped_column(Integer, default=0)
    classes_found: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[int] = mapped_column(Integer, default=0)
    mode: Mapped[str] = mapped_column(String(32))


class CrawlLog(Base):
    __tablename__ = "crawl_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    studio_id: Mapped[int | None] = mapped_column(ForeignKey("studios.id"), index=True)
    crawl_run_id: Mapped[int | None] = mapped_column(ForeignKey("crawl_runs.id"))
    level: Mapped[str] = mapped_column(String(16))
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    studio: Mapped["Studio | None"] = relationship(back_populates="crawl_logs")
