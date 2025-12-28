"""Initial schema with all tables

Revision ID: 001
Revises:
Create Date: 2024-12-28 17:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create companies table
    op.create_table(
        "companies",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("ein", sa.String(length=20), nullable=False),
        sa.Column("name", sa.String(length=500), nullable=False),
        sa.Column("website", sa.String(length=500), nullable=True),
        sa.Column("mission", sa.Text(), nullable=True),
        sa.Column("tax_year", sa.Integer(), nullable=False),
        sa.Column("total_revenue", sa.Numeric(precision=18, scale=2), nullable=True),
        sa.Column("total_expenses", sa.Numeric(precision=18, scale=2), nullable=True),
        sa.Column("total_assets", sa.Numeric(precision=18, scale=2), nullable=True),
        sa.Column("employee_count", sa.Integer(), nullable=True),
        sa.Column("prev_year_revenue", sa.Numeric(precision=18, scale=2), nullable=True),
        sa.Column("prev_year_expenses", sa.Numeric(precision=18, scale=2), nullable=True),
        sa.Column("prev_year_assets", sa.Numeric(precision=18, scale=2), nullable=True),
        sa.Column("prev_year_employee_count", sa.Integer(), nullable=True),
        sa.Column("filing_date", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=True),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("now()"), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        if_not_exists=True,
    )
    op.create_index("ix_companies_ein", "companies", ["ein"], unique=True, if_not_exists=True)
    op.create_index("ix_companies_name_search", "companies", ["name"], if_not_exists=True)
    op.create_index("ix_companies_tax_year", "companies", ["tax_year"], if_not_exists=True)

    # Create key_personnel table
    op.create_table(
        "key_personnel",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("full_name", sa.String(length=300), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("compensation", sa.Numeric(precision=18, scale=2), nullable=True),
        sa.Column("hours_per_week", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        if_not_exists=True,
    )
    op.create_index(
        "ix_key_personnel_company_id", "key_personnel", ["company_id"], if_not_exists=True
    )

    # Create expense_categories table
    op.create_table(
        "expense_categories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("company_id", sa.Integer(), nullable=False),
        sa.Column("category_name", sa.String(length=200), nullable=False),
        sa.Column("amount", sa.Numeric(precision=18, scale=2), nullable=True),
        sa.Column("tax_year", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        if_not_exists=True,
    )
    op.create_index(
        "ix_expense_categories_company_id", "expense_categories", ["company_id"], if_not_exists=True
    )
    op.create_index(
        "ix_expense_categories_tax_year", "expense_categories", ["tax_year"], if_not_exists=True
    )

    # Create dataset_jobs table
    op.create_table(
        "dataset_jobs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("url", sa.String(length=2000), nullable=False),
        sa.Column("celery_task_id", sa.String(length=100), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("files_total", sa.Integer(), nullable=True),
        sa.Column("files_processed", sa.Integer(), nullable=True),
        sa.Column("files_failed", sa.Integer(), nullable=True),
        sa.Column("companies_created", sa.Integer(), nullable=True),
        sa.Column("companies_updated", sa.Integer(), nullable=True),
        sa.Column("logs", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("file_errors", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("errors", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("result_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("now()"), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        if_not_exists=True,
    )
    op.create_index("ix_dataset_jobs_status", "dataset_jobs", ["status"], if_not_exists=True)
    op.create_index(
        "ix_dataset_jobs_created_at", "dataset_jobs", ["created_at"], if_not_exists=True
    )


def downgrade() -> None:
    op.drop_table("dataset_jobs")
    op.drop_table("expense_categories")
    op.drop_table("key_personnel")
    op.drop_table("companies")
