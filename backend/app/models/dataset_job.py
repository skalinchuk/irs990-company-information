"""Database model for dataset processing jobs."""

from datetime import datetime
from enum import Enum
from typing import Any

from sqlalchemy import DateTime, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class JobStatus(str, Enum):
    """Status of a dataset processing job."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class DatasetJob(Base):
    """
    Tracks dataset processing jobs.

    Stores the URL to process, current status, progress statistics,
    debug logs, and final results.
    """

    __tablename__ = "dataset_jobs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # Job configuration
    url: Mapped[str] = mapped_column(String(2000), nullable=False)
    celery_task_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Status tracking
    status: Mapped[str] = mapped_column(String(20), default=JobStatus.PENDING.value, nullable=False)

    # Progress tracking (updated during processing)
    files_total: Mapped[int] = mapped_column(default=0)
    files_processed: Mapped[int] = mapped_column(default=0)
    files_failed: Mapped[int] = mapped_column(default=0)
    companies_created: Mapped[int] = mapped_column(default=0)
    companies_updated: Mapped[int] = mapped_column(default=0)

    # Debug logs (stored as JSON array)
    logs: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB, nullable=True)

    # File errors (stored as JSON array with filename and error details)
    file_errors: Mapped[list[dict[str, Any]] | None] = mapped_column(JSONB, nullable=True)

    # Results and errors (stored as JSON) - legacy, keeping for compatibility
    errors: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    result_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_dataset_jobs_status", "status"),
        Index("ix_dataset_jobs_created_at", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<DatasetJob(id={self.id}, status={self.status}, url={self.url[:50]}...)>"

    @property
    def progress_percentage(self) -> float:
        """Calculate processing progress as a percentage."""
        if self.files_total == 0:
            return 0.0
        return round((self.files_processed + self.files_failed) / self.files_total * 100, 2)

    @property
    def duration_seconds(self) -> float | None:
        """Calculate job duration in seconds."""
        if not self.started_at:
            return None
        end_time = self.completed_at or datetime.utcnow()
        return (end_time - self.started_at).total_seconds()
