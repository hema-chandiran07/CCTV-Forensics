"""grant runtime role privileges

Revision ID: f588b3233e61
Revises: 041b5c0b0b84
Create Date: 2026-12-27 19:15:58.985797

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f588b3233e61"
down_revision: str | Sequence[str] | None = "041b5c0b0b84"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Give the restricted runtime role only what it needs (if the role exists)."""
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'forensics_app') THEN
                GRANT SELECT, INSERT ON evidence TO forensics_app;
                GRANT UPDATE (status) ON evidence TO forensics_app;
                GRANT SELECT, INSERT ON custody_log TO forensics_app;
                GRANT SELECT, INSERT ON log_checkpoint TO forensics_app;
            END IF;
        END
        $$
        """
    )


def downgrade() -> None:
    """Take the privileges back (if the role exists)."""
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'forensics_app') THEN
                REVOKE ALL ON evidence, custody_log, log_checkpoint FROM forensics_app;
            END IF;
        END
        $$
        """
    )
