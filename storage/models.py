"""SQLAlchemy models and database session management."""

from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def utc_now() -> datetime:
    return datetime.now(UTC)


class ChaosGroundTruth(Base):
    """Ground-truth record for injected failure scenarios (chaos)."""

    __tablename__ = "chaos_ground_truth"

    id = Column(Integer, primary_key=True, autoincrement=True)
    scenario = Column(String, nullable=False, index=True)
    started_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class DeploymentMarker(Base):
    """Record of a deployment event (used for correlation with incidents)."""

    __tablename__ = "deployment_markers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    service = Column(String, nullable=False, index=True)
    version = Column(String, nullable=True)
    deployed_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    description = Column(Text, nullable=True)


class Anomaly(Base):
    """Detected anomaly."""

    __tablename__ = "anomalies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    metric = Column(String, nullable=False, index=True)
    service = Column(String, nullable=False, index=True)
    detector = Column(String, nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    value = Column(Float, nullable=False)
    expected = Column(Float, nullable=True)
    lower = Column(Float, nullable=True)
    upper = Column(Float, nullable=True)
    score = Column(Float, nullable=False)
    direction = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class Incident(Base):
    """Grouped incident made of one or more anomalies."""

    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    service = Column(String, nullable=False, index=True)
    title = Column(String, nullable=False)
    severity = Column(String, nullable=False)
    status = Column(String, nullable=False, default="open")
    started_at = Column(DateTime(timezone=True), nullable=False)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    anomalies = relationship("Anomaly", backref="incident", lazy="select")


class Feedback(Base):
    """User feedback on an incident (useful / noise)."""

    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, autoincrement=True)
    incident_id = Column(
        Integer, ForeignKey("incidents.id"), nullable=False, index=True
    )
    useful = Column(Boolean, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class MetricSnapshot(Base):
    """Stored metric samples for detector baselines."""

    __tablename__ = "metric_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    metric = Column(String, nullable=False, index=True)
    service = Column(String, nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    value = Column(Float, nullable=False)