"""Company-related API endpoints."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.company import CompanyDetail, CompanyList
from app.services.company_service import CompanyService

router = APIRouter()


@router.get("", response_model=CompanyList)
async def get_companies(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page"),
    search: str | None = Query(None, description="Search by company name"),
    sort_by: Literal["revenue", "expenses", "assets", "employees", "name"] = Query(
        "name", description="Column to sort by"
    ),
    sort_order: Literal["asc", "desc"] = Query("asc", description="Sort direction"),
    db: AsyncSession = Depends(get_db),
) -> CompanyList:
    """
    Get paginated list of non-profit companies.

    This endpoint supports:
    - **Pagination**: Use `page` and `per_page` parameters
    - **Search**: Filter by company name using `search` parameter
    - **Sorting**: Sort by any numeric column using `sort_by` and `sort_order`

    The search is case-insensitive and matches partial names.
    All numeric fields include delta information (change from previous year).
    """
    service = CompanyService(db)
    return await service.get_companies(
        page=page,
        per_page=per_page,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/{company_id}", response_model=CompanyDetail)
async def get_company(
    company_id: int,
    db: AsyncSession = Depends(get_db),
) -> CompanyDetail:
    """
    Get detailed information for a specific company.

    Returns comprehensive company data including:
    - Basic information (name, website, mission)
    - Financial data with year-over-year deltas
    - Key personnel (officers, directors, key employees)
    - Expense breakdown by category
    - Computed analytics (financial status, staffing signal)
    """
    service = CompanyService(db)
    company = await service.get_company_by_id(company_id)

    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company with ID {company_id} not found",
        )

    return company
