"""Service for company-related database operations."""

from decimal import Decimal
from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.logging import get_logger
from app.models.company import Company, ExpenseCategory, KeyPersonnel
from app.schemas.company import (
    CompanyDetail,
    CompanyList,
    CompanyListItem,
    DeltaInfo,
    DeltaInfoInt,
    ExpenseCategorySchema,
    KeyPersonnelSchema,
    PaginationMeta,
)
from app.services.xml_parser import ParsedForm990

logger = get_logger(__name__)


SortColumn = Literal["revenue", "expenses", "assets", "employees", "name"]
SortOrder = Literal["asc", "desc"]


class CompanyService:
    """Service for company database operations and queries."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_companies(
        self,
        page: int = 1,
        per_page: int = 20,
        search: str | None = None,
        sort_by: SortColumn = "name",
        sort_order: SortOrder = "asc",
    ) -> CompanyList:
        """
        Get paginated list of companies with search and sorting.

        Args:
            page: Page number (1-indexed)
            per_page: Items per page
            search: Optional search term for company name
            sort_by: Column to sort by
            sort_order: Sort direction (asc/desc)

        Returns:
            CompanyList with items and pagination metadata
        """
        # Build base query
        query = select(Company)

        # Apply search filter
        if search:
            search_term = f"%{search.lower()}%"
            query = query.where(func.lower(Company.name).like(search_term))

        # Get total count for pagination
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total_items = total_result.scalar() or 0

        # Apply sorting
        sort_column_map = {
            "revenue": Company.total_revenue,
            "expenses": Company.total_expenses,
            "assets": Company.total_assets,
            "employees": Company.employee_count,
            "name": Company.name,
        }
        sort_col = sort_column_map.get(sort_by, Company.name)

        if sort_order == "desc":
            query = query.order_by(sort_col.desc())
        else:
            query = query.order_by(sort_col.asc())

        # Apply pagination
        offset = (page - 1) * per_page
        query = query.offset(offset).limit(per_page)

        # Execute query
        result = await self.db.execute(query)
        companies = result.scalars().all()

        # Calculate pagination metadata
        total_pages = (total_items + per_page - 1) // per_page if total_items > 0 else 0

        # Convert to response schema
        items = [self._to_list_item(company) for company in companies]

        return CompanyList(
            items=items,
            meta=PaginationMeta(
                page=page,
                per_page=per_page,
                total_items=total_items,
                total_pages=total_pages,
                has_next=page < total_pages,
                has_prev=page > 1,
            ),
        )

    async def get_company_by_id(self, company_id: int) -> CompanyDetail | None:
        """
        Get full company details by ID.

        Args:
            company_id: Company ID

        Returns:
            CompanyDetail or None if not found
        """
        query = (
            select(Company)
            .options(
                selectinload(Company.key_personnel),
                selectinload(Company.expense_categories),
            )
            .where(Company.id == company_id)
        )

        result = await self.db.execute(query)
        company = result.scalar_one_or_none()

        if not company:
            return None

        return self._to_detail(company)

    async def get_company_by_ein(self, ein: str) -> Company | None:
        """Get company by EIN."""
        query = select(Company).where(Company.ein == ein)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def create_or_update_company(self, parsed_data: ParsedForm990) -> tuple[Company, bool]:
        """
        Create or update a company from parsed Form 990 data.

        Args:
            parsed_data: Parsed Form 990 data

        Returns:
            Tuple of (Company, created: bool)
        """
        existing = await self.get_company_by_ein(parsed_data.ein)

        if existing:
            # Only update if this is a newer filing
            if parsed_data.tax_year >= existing.tax_year:
                return await self._update_company(existing, parsed_data), False
            else:
                return existing, False
        else:
            return await self._create_company(parsed_data), True

    async def _create_company(self, parsed_data: ParsedForm990) -> Company:
        """Create a new company from parsed data."""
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

        # Add key personnel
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

        # Add expense categories
        for expense in parsed_data.expense_categories:
            company.expense_categories.append(
                ExpenseCategory(
                    category_name=expense.category_name,
                    amount=expense.amount,
                    tax_year=parsed_data.tax_year,
                )
            )

        self.db.add(company)
        await self.db.flush()
        return company

    async def _update_company(self, company: Company, parsed_data: ParsedForm990) -> Company:
        """Update existing company with new parsed data."""
        # If we're updating from a newer year and have existing employee count,
        # use it as prior year data (since Form 990 doesn't include prior year employees)
        prev_year_employee_count = parsed_data.prev_year_employee_count
        if prev_year_employee_count is None and parsed_data.tax_year > company.tax_year:
            # Use the existing employee count as prior year count
            prev_year_employee_count = company.employee_count

        company.name = parsed_data.name
        company.website = parsed_data.website or company.website
        company.mission = parsed_data.mission or company.mission
        company.tax_year = parsed_data.tax_year
        company.total_revenue = parsed_data.total_revenue
        company.total_expenses = parsed_data.total_expenses
        company.total_assets = parsed_data.total_assets
        company.employee_count = parsed_data.employee_count
        company.prev_year_revenue = parsed_data.prev_year_revenue
        company.prev_year_expenses = parsed_data.prev_year_expenses
        company.prev_year_assets = parsed_data.prev_year_assets
        company.prev_year_employee_count = prev_year_employee_count

        # Update key personnel (replace all)
        company.key_personnel.clear()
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

        # Update expense categories (replace all for current year)
        company.expense_categories = [
            ec for ec in company.expense_categories if ec.tax_year != parsed_data.tax_year
        ]
        for expense in parsed_data.expense_categories:
            company.expense_categories.append(
                ExpenseCategory(
                    category_name=expense.category_name,
                    amount=expense.amount,
                    tax_year=parsed_data.tax_year,
                )
            )

        await self.db.flush()
        return company

    def _to_list_item(self, company: Company) -> CompanyListItem:
        """Convert Company model to CompanyListItem schema."""
        return CompanyListItem(
            id=company.id,
            ein=company.ein,
            name=company.name,
            website=company.website,
            mission=company.mission,
            tax_year=company.tax_year,
            revenue=DeltaInfo.calculate(company.total_revenue, company.prev_year_revenue),
            expenses=DeltaInfo.calculate(company.total_expenses, company.prev_year_expenses),
            assets=DeltaInfo.calculate(company.total_assets, company.prev_year_assets),
            employees=DeltaInfoInt.calculate(
                company.employee_count, company.prev_year_employee_count
            ),
        )

    def _to_detail(self, company: Company) -> CompanyDetail:
        """Convert Company model to CompanyDetail schema."""
        return CompanyDetail(
            id=company.id,
            ein=company.ein,
            name=company.name,
            website=company.website,
            mission=company.mission,
            tax_year=company.tax_year,
            revenue=DeltaInfo.calculate(company.total_revenue, company.prev_year_revenue),
            expenses=DeltaInfo.calculate(company.total_expenses, company.prev_year_expenses),
            assets=DeltaInfo.calculate(company.total_assets, company.prev_year_assets),
            employees=DeltaInfoInt.calculate(
                company.employee_count, company.prev_year_employee_count
            ),
            key_personnel=[
                KeyPersonnelSchema(
                    id=p.id,
                    full_name=p.full_name,
                    title=p.title,
                    compensation=p.compensation,
                    hours_per_week=float(p.hours_per_week) if p.hours_per_week else None,
                )
                for p in company.key_personnel
            ],
            expense_categories=[
                ExpenseCategorySchema(
                    id=ec.id,
                    category_name=ec.category_name,
                    amount=ec.amount,
                    tax_year=ec.tax_year,
                )
                for ec in company.expense_categories
            ],
        )
