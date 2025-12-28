"""Database models for company data from IRS 990 filings."""

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    pass


class Company(Base):
    """
    Non-profit company information extracted from IRS Form 990.

    Stores both current year and previous year data to calculate deltas.
    """

    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ein: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)

    # Basic information
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    website: Mapped[str | None] = mapped_column(String(500), nullable=True)
    mission: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Current year financial data
    tax_year: Mapped[int] = mapped_column(nullable=False)
    total_revenue: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    total_expenses: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    total_assets: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    employee_count: Mapped[int] = mapped_column(default=0)

    # Previous year financial data (for delta calculations)
    prev_year_revenue: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    prev_year_expenses: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    prev_year_assets: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    prev_year_employee_count: Mapped[int | None] = mapped_column(nullable=True)

    # Metadata
    filing_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    key_personnel: Mapped[list["KeyPersonnel"]] = relationship(
        back_populates="company",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    expense_categories: Mapped[list["ExpenseCategory"]] = relationship(
        back_populates="company",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_companies_name_search", "name"),
        Index("ix_companies_tax_year", "tax_year"),
    )

    def __repr__(self) -> str:
        return f"<Company(ein={self.ein}, name={self.name})>"


class KeyPersonnel(Base):
    """Key officers, directors, and highest compensated employees."""

    __tablename__ = "key_personnel"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"))

    full_name: Mapped[str] = mapped_column(String(300), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    compensation: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    hours_per_week: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)

    # Relationship
    company: Mapped["Company"] = relationship(back_populates="key_personnel")

    __table_args__ = (Index("ix_key_personnel_company_id", "company_id"),)

    def __repr__(self) -> str:
        return f"<KeyPersonnel(name={self.full_name}, title={self.title})>"


class ExpenseCategory(Base):
    """Expense breakdown by category from Form 990 Part IX."""

    __tablename__ = "expense_categories"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id", ondelete="CASCADE"))

    category_name: Mapped[str] = mapped_column(String(200), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), default=Decimal("0"))
    tax_year: Mapped[int] = mapped_column(nullable=False)

    # Relationship
    company: Mapped["Company"] = relationship(back_populates="expense_categories")

    __table_args__ = (
        Index("ix_expense_categories_company_id", "company_id"),
        Index("ix_expense_categories_tax_year", "tax_year"),
    )

    def __repr__(self) -> str:
        return f"<ExpenseCategory(category={self.category_name}, amount={self.amount})>"
