"""Celery tasks for dataset processing."""

import io
import zipfile
from datetime import datetime
from decimal import Decimal
from typing import Any, TypedDict

import requests
from celery import Task
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.celery_app import celery_app
from app.core.config import settings
from app.core.logging import get_logger
from app.models.company import Company, ExpenseCategory, KeyPersonnel
from app.models.dataset_job import DatasetJob, JobStatus
from app.services.xml_parser import Form990Parser

logger = get_logger(__name__)


class ProcessingStats(TypedDict):
    """Type definition for processing statistics."""

    files_total: int
    files_processed: int
    files_failed: int
    companies_created: int
    companies_updated: int
    errors: list[dict[str, str]]


# Create sync engine for Celery workers
sync_engine = create_engine(
    settings.database_url_sync,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)
SyncSessionLocal = sessionmaker(bind=sync_engine)


def add_job_log(db: Session, job_id: int, level: str, message: str) -> None:
    """Add a log entry to the job."""
    job = db.get(DatasetJob, job_id)
    if job:
        if job.logs is None:
            job.logs = []
        # Keep only last 500 log entries to avoid bloat
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": level,
            "message": message,
        }
        job.logs = (job.logs + [log_entry])[-500:]
        db.commit()


def add_file_error(db: Session, job_id: int, filename: str, error: str) -> None:
    """Add a file error to the job."""
    job = db.get(DatasetJob, job_id)
    if job:
        if job.file_errors is None:
            job.file_errors = []
        error_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "filename": filename,
            "error": error,
        }
        # Keep all file errors (up to 10000)
        if len(job.file_errors) < 10000:
            job.file_errors = job.file_errors + [error_entry]
        db.commit()


def update_job_progress(
    db: Session,
    job_id: int,
    files_processed: int = 0,
    files_failed: int = 0,
    companies_created: int = 0,
    companies_updated: int = 0,
    files_total: int | None = None,
) -> None:
    """Update job progress in the database."""
    job = db.get(DatasetJob, job_id)
    if job:
        if files_total is not None:
            job.files_total = files_total
        job.files_processed = files_processed
        job.files_failed = files_failed
        job.companies_created = companies_created
        job.companies_updated = companies_updated
        db.commit()


def mark_job_started(db: Session, job_id: int, celery_task_id: str) -> None:
    """Mark a job as started."""
    job = db.get(DatasetJob, job_id)
    if job:
        job.status = JobStatus.PROCESSING.value
        job.celery_task_id = celery_task_id
        job.started_at = datetime.utcnow()
        job.logs = []  # Initialize logs
        job.file_errors = []  # Initialize file errors
        db.commit()


def mark_job_completed(
    db: Session,
    job_id: int,
    success: bool,
    message: str,
    errors: list[dict[str, Any]] | None = None,
) -> None:
    """Mark a job as completed or failed."""
    job = db.get(DatasetJob, job_id)
    if job:
        job.status = JobStatus.COMPLETED.value if success else JobStatus.FAILED.value
        job.completed_at = datetime.utcnow()
        job.result_message = message
        if errors:
            job.errors = {"items": errors[:100], "total": len(errors)}
        db.commit()


@celery_app.task(bind=True, max_retries=3)
def process_dataset_task(self: Task, job_id: int) -> dict[str, Any]:
    """
    Celery task to process an IRS Form 990 dataset.

    Downloads the ZIP file, extracts XML files, parses them,
    and stores the data in the database. Updates progress
    throughout the process.
    """
    db = SyncSessionLocal()
    parser = Form990Parser()

    try:
        # Get the job
        job = db.get(DatasetJob, job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        # Mark as started
        mark_job_started(db, job_id, self.request.id)
        add_job_log(db, job_id, "INFO", f"Starting dataset processing for URL: {job.url}")
        logger.info(f"Starting dataset processing for job {job_id}: {job.url}")

        # Download the ZIP file
        add_job_log(db, job_id, "INFO", "Downloading ZIP file...")
        logger.info(f"Downloading ZIP file from: {job.url}")
        response = requests.get(job.url, timeout=settings.download_timeout)
        response.raise_for_status()
        zip_data = response.content
        size_mb = len(zip_data) / (1024 * 1024)
        add_job_log(db, job_id, "INFO", f"Downloaded {size_mb:.2f} MB")
        logger.info(f"Downloaded {len(zip_data)} bytes")

        # Process the ZIP file
        add_job_log(db, job_id, "INFO", "Extracting and processing XML files...")
        stats = process_zip_file(db, job_id, zip_data, parser)

        # Mark as completed
        if stats["files_failed"] == 0 and stats["files_processed"] > 0:
            status = "success"
            message = f"Successfully processed {stats['files_processed']} files"
        elif stats["files_processed"] > 0:
            status = "partial"
            message = (
                f"Processed {stats['files_processed']} files with {stats['files_failed']} failures"
            )
        else:
            status = "failed"
            message = "No files were processed successfully"

        add_job_log(db, job_id, "INFO", f"Processing complete: {message}")
        add_job_log(
            db,
            job_id,
            "INFO",
            f"Companies created: {stats['companies_created']}, updated: {stats['companies_updated']}",
        )

        mark_job_completed(
            db,
            job_id,
            success=(status in ["success", "partial"]),
            message=message,
            errors=stats.get("errors"),
        )

        logger.info(f"Job {job_id} completed: {message}")
        return {"status": status, "message": message, "stats": stats}

    except requests.HTTPError as e:
        error_msg = f"HTTP error downloading ZIP: {str(e)}"
        logger.error(error_msg)
        add_job_log(db, job_id, "ERROR", error_msg)
        mark_job_completed(db, job_id, success=False, message=error_msg)
        raise

    except zipfile.BadZipFile as e:
        error_msg = f"Invalid ZIP file: {str(e)}"
        logger.error(error_msg)
        add_job_log(db, job_id, "ERROR", error_msg)
        mark_job_completed(db, job_id, success=False, message=error_msg)
        raise

    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        logger.error(error_msg)
        add_job_log(db, job_id, "ERROR", error_msg)
        mark_job_completed(db, job_id, success=False, message=error_msg)
        raise

    finally:
        db.close()


def process_zip_file(
    db: Session,
    job_id: int,
    zip_data: bytes,
    parser: Form990Parser,
) -> ProcessingStats:
    """Process a ZIP file containing IRS Form 990 XML files."""
    stats: ProcessingStats = {
        "files_total": 0,
        "files_processed": 0,
        "files_failed": 0,
        "companies_created": 0,
        "companies_updated": 0,
        "errors": [],
    }

    with zipfile.ZipFile(io.BytesIO(zip_data)) as zf:
        # Get list of XML files
        xml_files = [name for name in zf.namelist() if name.lower().endswith(".xml")]
        stats["files_total"] = len(xml_files)

        # Update job with total files
        update_job_progress(db, job_id, files_total=len(xml_files))
        add_job_log(db, job_id, "INFO", f"Found {len(xml_files)} XML files in archive")
        logger.info(f"Found {len(xml_files)} XML files in archive")

        # Process each file
        batch_size = settings.batch_size
        for i, filename in enumerate(xml_files):
            try:
                xml_content = zf.read(filename)
                parsed_data = parser.parse(xml_content, filename)

                if parsed_data is None:
                    error_msg = "Failed to parse XML - missing required fields"
                    stats["errors"].append({"filename": filename, "error": error_msg})
                    add_file_error(db, job_id, filename, error_msg)
                    stats["files_failed"] += 1
                    continue

                # Save to database
                created = save_company(db, parsed_data)
                if created:
                    stats["companies_created"] += 1
                else:
                    stats["companies_updated"] += 1
                stats["files_processed"] += 1

            except Exception as e:
                error_msg = str(e)
                logger.warning(f"Error processing {filename}: {error_msg}")
                stats["errors"].append({"filename": filename, "error": error_msg})
                add_file_error(db, job_id, filename, error_msg)
                stats["files_failed"] += 1

            # Update progress periodically
            if (i + 1) % batch_size == 0:
                progress_pct = ((i + 1) / len(xml_files)) * 100
                update_job_progress(
                    db,
                    job_id,
                    files_processed=stats["files_processed"],
                    files_failed=stats["files_failed"],
                    companies_created=stats["companies_created"],
                    companies_updated=stats["companies_updated"],
                )
                add_job_log(
                    db,
                    job_id,
                    "DEBUG",
                    f"Progress: {i + 1}/{len(xml_files)} files ({progress_pct:.1f}%) - "
                    f"Created: {stats['companies_created']}, Updated: {stats['companies_updated']}, Errors: {stats['files_failed']}",
                )
                db.commit()
                logger.info(f"Progress: {i + 1}/{len(xml_files)} files processed")

        # Final commit
        db.commit()

    return stats


def save_company(db: Session, parsed_data: Any) -> bool:
    """Save or update a company from parsed Form 990 data. Returns True if created."""
    # Check for existing company
    existing = db.query(Company).filter(Company.ein == parsed_data.ein).first()

    if existing:
        # Only update if this is a newer filing
        if parsed_data.tax_year >= existing.tax_year:
            # If we're updating from a newer year and have existing employee count,
            # use it as prior year data (since Form 990 doesn't include prior year employees)
            prev_year_employee_count = parsed_data.prev_year_employee_count
            if prev_year_employee_count is None and parsed_data.tax_year > existing.tax_year:
                # Use the existing employee count as prior year count
                prev_year_employee_count = existing.employee_count

            existing.name = parsed_data.name
            existing.website = parsed_data.website or existing.website
            existing.mission = parsed_data.mission or existing.mission
            existing.tax_year = parsed_data.tax_year
            existing.total_revenue = parsed_data.total_revenue
            existing.total_expenses = parsed_data.total_expenses
            existing.total_assets = parsed_data.total_assets
            existing.employee_count = parsed_data.employee_count
            existing.prev_year_revenue = parsed_data.prev_year_revenue
            existing.prev_year_expenses = parsed_data.prev_year_expenses
            existing.prev_year_assets = parsed_data.prev_year_assets
            existing.prev_year_employee_count = prev_year_employee_count

            # Update key personnel
            db.query(KeyPersonnel).filter(KeyPersonnel.company_id == existing.id).delete()
            for person in parsed_data.key_personnel:
                existing.key_personnel.append(
                    KeyPersonnel(
                        full_name=person.full_name,
                        title=person.title,
                        compensation=person.compensation,
                        hours_per_week=(
                            Decimal(str(person.hours_per_week)) if person.hours_per_week else None
                        ),
                    )
                )

            # Update expense categories
            db.query(ExpenseCategory).filter(
                ExpenseCategory.company_id == existing.id,
                ExpenseCategory.tax_year == parsed_data.tax_year,
            ).delete()
            for expense in parsed_data.expense_categories:
                existing.expense_categories.append(
                    ExpenseCategory(
                        category_name=expense.category_name,
                        amount=expense.amount,
                        tax_year=parsed_data.tax_year,
                    )
                )

        return False
    else:
        # Create new company
        company = Company(
            ein=parsed_data.ein,
            name=parsed_data.name,
            website=parsed_data.website,
            mission=parsed_data.mission,
            tax_year=parsed_data.tax_year,
            total_revenue=parsed_data.total_revenue,
            total_expenses=parsed_data.total_expenses,
            total_assets=parsed_data.total_assets,
            employee_count=parsed_data.employee_count,
            prev_year_revenue=parsed_data.prev_year_revenue,
            prev_year_expenses=parsed_data.prev_year_expenses,
            prev_year_assets=parsed_data.prev_year_assets,
            prev_year_employee_count=parsed_data.prev_year_employee_count,
        )

        for person in parsed_data.key_personnel:
            company.key_personnel.append(
                KeyPersonnel(
                    full_name=person.full_name,
                    title=person.title,
                    compensation=person.compensation,
                    hours_per_week=(
                        Decimal(str(person.hours_per_week)) if person.hours_per_week else None
                    ),
                )
            )

        for expense in parsed_data.expense_categories:
            company.expense_categories.append(
                ExpenseCategory(
                    category_name=expense.category_name,
                    amount=expense.amount,
                    tax_year=parsed_data.tax_year,
                )
            )

        db.add(company)
        return True
