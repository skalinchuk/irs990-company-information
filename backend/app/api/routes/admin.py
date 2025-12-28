"""Admin API endpoints for managing dataset jobs."""

from typing import Literal, cast

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.logging import get_logger
from app.core.security import verify_api_key
from app.models.dataset_job import DatasetJob, JobStatus
from app.schemas.admin import (
    FileError,
    JobCreate,
    JobCreateResponse,
    JobListResponse,
    JobResponse,
    LogEntry,
)
from app.tasks.dataset_tasks import process_dataset_task

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "/jobs",
    response_model=JobListResponse,
    dependencies=[Depends(verify_api_key)],
)
async def list_jobs(
    status_filter: Literal["all", "pending", "processing", "completed", "failed"] = Query(
        "all", alias="status", description="Filter by job status"
    ),
    limit: int = Query(50, ge=1, le=200, description="Maximum number of jobs to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    db: AsyncSession = Depends(get_db),
) -> JobListResponse:
    """
    List all dataset processing jobs.

    **Authentication Required**: Requires valid API key in `X-API-Key` header.

    Returns jobs ordered by creation date (newest first).
    """
    # Build query
    query = select(DatasetJob)

    if status_filter != "all":
        query = query.where(DatasetJob.status == status_filter)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # Get jobs with pagination
    query = query.order_by(desc(DatasetJob.created_at)).offset(offset).limit(limit)
    result = await db.execute(query)
    jobs = result.scalars().all()

    # Convert to response (exclude logs and file_errors for list view)
    items = [
        JobResponse(
            id=job.id,
            url=job.url,
            status=cast(Literal["pending", "processing", "completed", "failed"], job.status),
            celery_task_id=job.celery_task_id,
            files_total=job.files_total,
            files_processed=job.files_processed,
            files_failed=job.files_failed,
            companies_created=job.companies_created,
            companies_updated=job.companies_updated,
            progress_percentage=job.progress_percentage,
            logs=None,  # Don't include in list view
            file_errors=None,  # Don't include in list view
            result_message=job.result_message,
            errors=job.errors,
            created_at=job.created_at,
            started_at=job.started_at,
            completed_at=job.completed_at,
            duration_seconds=job.duration_seconds,
        )
        for job in jobs
    ]

    return JobListResponse(items=items, total=total)


@router.get(
    "/jobs/{job_id}",
    response_model=JobResponse,
    dependencies=[Depends(verify_api_key)],
)
async def get_job(
    job_id: int,
    db: AsyncSession = Depends(get_db),
) -> JobResponse:
    """
    Get details of a specific dataset job.

    **Authentication Required**: Requires valid API key in `X-API-Key` header.
    """
    query = select(DatasetJob).where(DatasetJob.id == job_id)
    result = await db.execute(query)
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    # Convert logs and file_errors to proper types
    logs = [LogEntry(**entry) for entry in job.logs] if job.logs else None
    file_errors = [FileError(**entry) for entry in job.file_errors] if job.file_errors else None

    return JobResponse(
        id=job.id,
        url=job.url,
        status=cast(Literal["pending", "processing", "completed", "failed"], job.status),
        celery_task_id=job.celery_task_id,
        files_total=job.files_total,
        files_processed=job.files_processed,
        files_failed=job.files_failed,
        companies_created=job.companies_created,
        companies_updated=job.companies_updated,
        progress_percentage=job.progress_percentage,
        logs=logs,
        file_errors=file_errors,
        result_message=job.result_message,
        errors=job.errors,
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        duration_seconds=job.duration_seconds,
    )


@router.post(
    "/jobs",
    response_model=JobCreateResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(verify_api_key)],
)
async def create_job(
    request: JobCreate,
    db: AsyncSession = Depends(get_db),
) -> JobCreateResponse:
    """
    Create a new dataset processing job.

    **Authentication Required**: Requires valid API key in `X-API-Key` header.

    The job will be queued for processing by a Celery worker.
    You can check the status using GET /api/admin/jobs/{job_id}.
    """
    # Create the job record
    job = DatasetJob(
        url=str(request.irs_zip_url),
        status=JobStatus.PENDING.value,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    logger.info(f"Created dataset job {job.id} for URL: {job.url}")

    # Queue the Celery task
    try:
        task = process_dataset_task.delay(job.id)
        logger.info(f"Queued Celery task {task.id} for job {job.id}")
    except Exception as e:
        logger.error(f"Failed to queue task for job {job.id}: {e}")
        # Job is still created, will be picked up when worker is available

    return JobCreateResponse(
        id=job.id,
        status="queued",
        message=f"Job {job.id} created and queued for processing",
    )


@router.get(
    "/stats",
    dependencies=[Depends(verify_api_key)],
)
async def get_stats(
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Get statistics about dataset processing jobs.

    **Authentication Required**: Requires valid API key in `X-API-Key` header.
    """
    # Count jobs by status
    status_counts = {}
    for status_value in [s.value for s in JobStatus]:
        query = select(func.count()).where(DatasetJob.status == status_value)
        result = await db.execute(query)
        status_counts[status_value] = result.scalar() or 0

    # Get totals
    totals_query = select(
        func.sum(DatasetJob.files_processed).label("total_files_processed"),
        func.sum(DatasetJob.companies_created).label("total_companies_created"),
        func.sum(DatasetJob.companies_updated).label("total_companies_updated"),
    ).where(DatasetJob.status == JobStatus.COMPLETED.value)

    result = await db.execute(totals_query)
    totals = result.one()

    return {
        "jobs_by_status": status_counts,
        "total_files_processed": totals.total_files_processed or 0,
        "total_companies_created": totals.total_companies_created or 0,
        "total_companies_updated": totals.total_companies_updated or 0,
    }
