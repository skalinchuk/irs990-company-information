"""Pydantic schemas for company-related API endpoints."""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, computed_field


class DeltaInfo(BaseModel):
    """Delta information comparing current vs previous year."""

    current_value: Decimal
    previous_value: Decimal | None = None
    absolute_change: Decimal | None = None
    percentage_change: float | None = None

    @classmethod
    def calculate(cls, current: Decimal, previous: Decimal | None) -> "DeltaInfo":
        """Calculate delta between current and previous values."""
        if previous is None or previous == 0:
            return cls(
                current_value=current,
                previous_value=previous,
                absolute_change=None,
                percentage_change=None,
            )

        absolute = current - previous
        percentage = float((absolute / previous) * 100)

        return cls(
            current_value=current,
            previous_value=previous,
            absolute_change=absolute,
            percentage_change=round(percentage, 2),
        )


class DeltaInfoInt(BaseModel):
    """Delta information for integer values (like employee count)."""

    current_value: int
    previous_value: int | None = None
    absolute_change: int | None = None
    percentage_change: float | None = None

    @classmethod
    def calculate(cls, current: int, previous: int | None) -> "DeltaInfoInt":
        """Calculate delta between current and previous values."""
        if previous is None or previous == 0:
            return cls(
                current_value=current,
                previous_value=previous,
                absolute_change=None,
                percentage_change=None,
            )

        absolute = current - previous
        percentage = float((absolute / previous) * 100)

        return cls(
            current_value=current,
            previous_value=previous,
            absolute_change=absolute,
            percentage_change=round(percentage, 2),
        )


class KeyPersonnelSchema(BaseModel):
    """Schema for key personnel information."""

    id: int
    full_name: str
    title: str
    compensation: Decimal | None = None
    hours_per_week: float | None = None

    class Config:
        from_attributes = True


class ExpenseCategorySchema(BaseModel):
    """Schema for expense category breakdown."""

    id: int
    category_name: str
    amount: Decimal
    tax_year: int

    class Config:
        from_attributes = True


class CompanyListItem(BaseModel):
    """Company data for table view."""

    id: int
    ein: str
    name: str
    website: str | None = None
    mission: str | None = None
    tax_year: int

    # Financial data with deltas
    revenue: DeltaInfo
    expenses: DeltaInfo
    assets: DeltaInfo
    employees: DeltaInfoInt

    class Config:
        from_attributes = True


class PaginationMeta(BaseModel):
    """Pagination metadata."""

    page: int
    per_page: int
    total_items: int
    total_pages: int
    has_next: bool
    has_prev: bool


class CompanyList(BaseModel):
    """Paginated list of companies."""

    items: list[CompanyListItem]
    meta: PaginationMeta


class CompanyDetail(BaseModel):
    """Full company detail for the detail view page."""

    id: int
    ein: str
    name: str
    website: str | None = None
    mission: str | None = None
    tax_year: int

    # Financial data with deltas
    revenue: DeltaInfo
    expenses: DeltaInfo
    assets: DeltaInfo
    employees: DeltaInfoInt

    # Key personnel
    key_personnel: list[KeyPersonnelSchema]

    # Expense categories
    expense_categories: list[ExpenseCategorySchema]

    # Computed analytics
    @computed_field  # type: ignore[misc]
    @property
    def financial_status(self) -> Literal["Profitable", "Scaling", "Unknown"]:
        """
        Determine if organization is Profitable or Scaling.

        Profitable: Revenue > Expenses
        Scaling: Expenses growing faster than Revenue
        """
        if self.revenue.current_value > self.expenses.current_value:
            return "Profitable"

        # Check if expenses are growing faster than revenue
        rev_growth = self.revenue.percentage_change or 0
        exp_growth = self.expenses.percentage_change or 0

        if exp_growth > rev_growth:
            return "Scaling"

        return "Unknown"

    @computed_field  # type: ignore[misc]
    @property
    def staffing_signal(self) -> Literal["Growing", "Stable", "Shrinking", "Unknown"]:
        """
        Determine staffing trend based on employee count change.

        Growing: More employees than last year
        Stable: Same number of employees
        Shrinking: Fewer employees than last year
        """
        if self.employees.absolute_change is None:
            return "Unknown"

        if self.employees.absolute_change > 0:
            return "Growing"
        elif self.employees.absolute_change < 0:
            return "Shrinking"
        else:
            return "Stable"

    class Config:
        from_attributes = True


class DatasetRequest(BaseModel):
    """Request body for dataset ingestion endpoint."""

    irs_zip_url: HttpUrl = Field(
        ...,
        alias="irsZipUrl",
        description="URL to the IRS Form 990 ZIP file",
        examples=["https://apps.irs.gov/pub/epostcard/990/xml/2025/2025_TEOS_XML_01A.zip"],
    )

    class Config:
        populate_by_name = True


class DatasetResponse(BaseModel):
    """Response from dataset ingestion endpoint."""

    status: Literal["success", "partial", "failed"]
    message: str
    stats: dict
