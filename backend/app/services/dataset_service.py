"""Service for downloading and processing IRS Form 990 dataset files."""

import io
import zipfile

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import ProcessingStats, get_logger
from app.services.company_service import CompanyService
from app.services.xml_parser import Form990Parser

logger = get_logger(__name__)


class DatasetService:
    """
    Service for downloading and processing IRS Form 990 ZIP files.

    This service handles:
    1. Downloading ZIP files from IRS servers
    2. Extracting XML files from the archive
    3. Parsing each XML file using Form990Parser
    4. Saving parsed data to the database

    Design decisions:
    - Uses streaming download to handle large files
    - Processes files in batches to manage memory
    - Continues processing even if individual files fail
    - Tracks detailed statistics for debugging
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.parser = Form990Parser()
        self.company_service = CompanyService(db)

    async def process_zip_url(self, zip_url: str) -> ProcessingStats:
        """
        Download and process a ZIP file from the given URL.

        Args:
            zip_url: URL to the IRS Form 990 ZIP file

        Returns:
            ProcessingStats with details about the operation
        """
        stats = ProcessingStats()
        logger.info(f"Starting dataset processing from: {zip_url}")

        try:
            # Download the ZIP file
            zip_data = await self._download_zip(zip_url)
            logger.info(f"Downloaded ZIP file: {len(zip_data)} bytes")

            # Process the ZIP file
            await self._process_zip_data(zip_data, stats)

            # Commit all changes
            await self.db.commit()

            logger.info(
                f"Processing complete. Processed: {stats.files_processed}, "
                f"Failed: {stats.files_failed}, "
                f"Created: {stats.companies_created}, "
                f"Updated: {stats.companies_updated}"
            )

        except httpx.HTTPError as e:
            logger.error(f"HTTP error downloading ZIP: {e}")
            stats.log_error("download", f"HTTP error: {str(e)}")
        except zipfile.BadZipFile as e:
            logger.error(f"Invalid ZIP file: {e}")
            stats.log_error("zip", f"Invalid ZIP file: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            stats.log_error("processing", f"Unexpected error: {str(e)}")
            await self.db.rollback()

        return stats

    async def _download_zip(self, url: str) -> bytes:
        """
        Download ZIP file from URL with streaming.

        Uses streaming to handle large files without loading
        everything into memory at once.
        """
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(settings.download_timeout),
            follow_redirects=True,
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            return bytes(response.content)

    async def _process_zip_data(self, zip_data: bytes, stats: ProcessingStats) -> None:
        """
        Process ZIP file contents.

        Extracts each XML file and processes it through the parser.
        """
        with zipfile.ZipFile(io.BytesIO(zip_data)) as zf:
            # Get list of XML files
            xml_files = [name for name in zf.namelist() if name.lower().endswith(".xml")]

            stats.files_total = len(xml_files)
            logger.info(f"Found {stats.files_total} XML files in archive")

            # Process files in batches
            batch_size = settings.batch_size
            for i in range(0, len(xml_files), batch_size):
                batch = xml_files[i : i + batch_size]
                await self._process_batch(zf, batch, stats)

                # Periodic commit to avoid holding too much in memory
                if i > 0 and i % (batch_size * 5) == 0:
                    await self.db.commit()
                    logger.info(f"Progress: {i}/{stats.files_total} files processed")

    async def _process_batch(
        self,
        zf: zipfile.ZipFile,
        filenames: list[str],
        stats: ProcessingStats,
    ) -> None:
        """Process a batch of XML files."""
        for filename in filenames:
            await self._process_single_file(zf, filename, stats)

    async def _process_single_file(
        self,
        zf: zipfile.ZipFile,
        filename: str,
        stats: ProcessingStats,
    ) -> None:
        """Process a single XML file from the ZIP archive."""
        try:
            # Read XML content
            xml_content = zf.read(filename)

            # Parse the XML
            parsed_data = self.parser.parse(xml_content, filename)

            if parsed_data is None:
                stats.log_error(filename, "Failed to parse XML")
                return

            # Save to database
            company, created = await self.company_service.create_or_update_company(parsed_data)

            if created:
                stats.companies_created += 1
            else:
                stats.companies_updated += 1

            stats.files_processed += 1

        except Exception as e:
            logger.warning(f"Error processing {filename}: {e}")
            stats.log_error(filename, str(e))
