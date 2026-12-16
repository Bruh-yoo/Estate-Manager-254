"""
Add missing unique constraints for M-PESA idempotency keys.

Revision ID: 007_mpesa_idempotency_unique
Revises: 006_phase_3_advanced_features
Created: 2026-09-09
Description: Aligns the database with backend/app/models/finance.py where
    MPESTATransaction.merchant_request_id and checkout_request_id are
    unique (idempotency keys). Uses conditional unique indexes so the
    migration is idempotent, safe to re-run, and skips NULLs (Postgres
    partial indexes). Downgrade drops both indexes if present.

Run with: alembic upgrade head
"""

# revision identifiers, used by Alembic.
revision = "007_mpesa_idempotency_unique"
down_revision = "006_phase_3_advanced_features"
branch_labels = None
depends_on = None

import sqlalchemy as sa

from alembic import op


def _index_exists(bind, index_name: str) -> bool:
    insp = sa.inspect(bind)
    for table in ("mpesa_transactions",):
        try:
            for idx in insp.get_indexes(table):
                if idx.get("name") == index_name:
                    return True
        except Exception:
            continue
    return False


def upgrade() -> None:
    bind = op.get_bind()
    dialect = bind.dialect.name if bind is not None else ""
    # De-duplicate existing rows first (keep lowest id per value) so the
    # unique indexes can be created on databases with legacy duplicates.
    for column in ("merchant_request_id", "checkout_request_id"):
        bind.execute(
            sa.text(
                f"""
                UPDATE mpesa_transactions AS dup
                SET {column} = NULL
                WHERE dup.{column} IS NOT NULL
                  AND dup.id NOT IN (
                      SELECT MIN(id) FROM mpesa_transactions
                      WHERE {column} IS NOT NULL
                      GROUP BY {column}
                  )
                """
            )
        )
    # Partial unique indexes: enforce uniqueness only for non-NULL values
    # so multiple pending rows with NULL keys never collide. The WHERE
    # clause is Postgres-only (SQLite DDL ignores it via dialect check).
    kwargs_merchant = (
        {"postgresql_where": sa.text("merchant_request_id IS NOT NULL")}
        if dialect == "postgresql"
        else {}
    )
    kwargs_checkout = (
        {"postgresql_where": sa.text("checkout_request_id IS NOT NULL")}
        if dialect == "postgresql"
        else {}
    )
    if not _index_exists(bind, "uq_mpesa_merchant_request_id"):
        op.create_index(
            "uq_mpesa_merchant_request_id",
            "mpesa_transactions",
            ["merchant_request_id"],
            unique=True,
            **kwargs_merchant,
        )
    if not _index_exists(bind, "uq_mpesa_checkout_request_id"):
        op.create_index(
            "uq_mpesa_checkout_request_id",
            "mpesa_transactions",
            ["checkout_request_id"],
            unique=True,
            **kwargs_checkout,
        )


def downgrade() -> None:
    bind = op.get_bind()
    if _index_exists(bind, "uq_mpesa_checkout_request_id"):
        op.drop_index("uq_mpesa_checkout_request_id", table_name="mpesa_transactions")
    if _index_exists(bind, "uq_mpesa_merchant_request_id"):
        op.drop_index("uq_mpesa_merchant_request_id", table_name="mpesa_transactions")
