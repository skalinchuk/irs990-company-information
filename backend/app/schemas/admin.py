"""Pydantic schemas for admin API endpoints."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl


class JobCreate(BaseModel):
    """Request body for creating a new dataset job."""

    irs_zip_url: HttpUrl = Field(
        ...,
        alias="irsZipUrl",
        description="URL to the IRS Form 990 ZIP file",
        examples=["https://apps.irs.gov/pub/epostcard/990/xml/2025/2025_TEOS_XML_01A.zip"],
    )

    class Config:
        populate_by_name = True


class LogEntry(BaseModel):
    """A single log entry."""

    timestamp: str
    level: str
    message: str


class FileError(BaseModel):
    """A file processing error."""

    timestamp: str
    filename: str
    error: str


class JobResponse(BaseModel):
    """Response schema for a dataset job."""

    id: int
    url: str
    status: Literal["pending", "processing", "completed", "failed"]
    celery_task_id: str | None = None

    # Progress
    files_total: int
    files_processed: int
    files_failed: int
    companies_created: int
    companies_updated: int
    progress_percentage: float

    # Debug logs and file errors
    logs: list[LogEntry] | None = None
    file_errors: list[FileError] | None = None

    # Results (legacy)
    result_message: str | None = None
    errors: dict[str, Any] | None = None

    # Timestamps
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_seconds: float | None = None

    class Config:
        from_attributes = True


class JobListResponse(BaseModel):
    """Response schema for list of jobs."""

    items: list[JobResponse]
    total: int


class JobCreateResponse(BaseModel):
    """Response after creating a job."""

    id: int
    status: str
    message: str
