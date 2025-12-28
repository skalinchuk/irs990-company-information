"""Dataset ingestion API endpoint."""

from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.logging import get_logger
from app.core.security import verify_api_key
from app.schemas.company import DatasetRequest, DatasetResponse
from app.services.dataset_service import DatasetService

router = APIRouter()
logger = get_logger(__name__)


@router.post(
    "",
    response_model=DatasetResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(verify_api_key)],
)
async def ingest_dataset(
    request: DatasetRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> DatasetResponse:
    """
    Ingest IRS Form 990 dataset from a ZIP file URL.

    **Authentication Required**: This endpoint requires a valid API key
    in the `X-API-Key` header.

    The endpoint accepts a URL to an IRS Form 990 ZIP file and processes
    all XML filings contained within. Processing happens synchronously
    to provide immediate feedback on results.

    **Request Body**:
    ```json
    {
        "irsZipUrl": "https://apps.irs.gov/pub/epostcard/990/xml/2025/2025_TEOS_XML_01A.zip"
    }
    ```

    **Processing Details**:
    - Downloads the ZIP file from the IRS server
    - Extracts and parses each XML file
    - Creates or updates company records in the database
    - Tracks statistics and errors for debugging

    **Response** includes:
    - Overall status (success/partial/failed)
    - Number of files processed
    - Number of companies created/updated
    - Any errors encountered (limited to first 100)
    """
    service = DatasetService(db)
    stats = await service.process_zip_url(str(request.irs_zip_url))

    # Determine status based on results
    status_result: Literal["success", "partial", "failed"]
    if stats.files_failed == 0 and stats.files_processed > 0:
        status_result = "success"
        message = f"Successfully processed {stats.files_processed} files"
    elif stats.files_processed > 0:
        status_result = "partial"
        message = f"Processed {stats.files_processed} files with " f"{stats.files_failed} failures"
    else:
        status_result = "failed"
        message = "No files were processed successfully"

    return DatasetResponse(
        status=status_result,
        message=message,
        stats=stats.to_dict(),
    )
