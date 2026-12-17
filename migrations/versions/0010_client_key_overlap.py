"""masa tumpang rotasi key klien (TASK-25)

`rotate-client --overlap-hours N` menyimpan key lama di `prev_key_*` sampai
`prev_key_expires_at`, supaya klien sempat mengganti key tanpa putus. Key lama hanya diterima
selama klien masih `active`; revoke menghapusnya.

Revision ID: 0010_client_key_overlap
Revises: 0009_worker_heartbeats
Create Date: 2026-12-17
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0010_client_key_overlap"
down_revision: str | None = "0009_worker_heartbeats"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UPGRADE = [
    """
    ALTER TABLE mcp.api_clients
      ADD COLUMN prev_key_prefix     varchar(8) UNIQUE,
      ADD COLUMN prev_key_hash       char(64),
      ADD COLUMN prev_key_expires_at timestamptz,
      ADD CONSTRAINT api_clients_prev_key_complete CHECK (
        (prev_key_prefix IS NULL) = (prev_key_hash IS NULL)
        AND (prev_key_prefix IS NULL) = (prev_key_expires_at IS NULL)
      )
    """,
]


def upgrade() -> None:
    for statement in UPGRADE:
        op.execute(statement)


def downgrade() -> None:
    op.execute(
        """
        ALTER TABLE mcp.api_clients
          DROP CONSTRAINT IF EXISTS api_clients_prev_key_complete,
          DROP COLUMN IF EXISTS prev_key_expires_at,
          DROP COLUMN IF EXISTS prev_key_hash,
          DROP COLUMN IF EXISTS prev_key_prefix
        """
    )
