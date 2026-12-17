"""heartbeat proses worker untuk `/health/ready` (TASK-24)

`mcp.worker_heartbeats`: satu baris per proses worker, diperbarui tiap putaran reap (15 s) dan
dihapus saat worker berhenti dengan rapi. Heartbeat per job (`mcp.jobs.heartbeat_at`) tidak
cukup: worker yang menganggur tidak punya job, jadi tidak bisa dibedakan dari worker yang mati.

Revision ID: 0009_worker_heartbeats
Revises: 0008_knowledge_assets
Create Date: 2026-12-17
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0009_worker_heartbeats"
down_revision: str | None = "0008_knowledge_assets"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UPGRADE = [
    """
    CREATE TABLE mcp.worker_heartbeats (
      worker_id   varchar(64)  PRIMARY KEY,
      kinds       text[]       NOT NULL DEFAULT '{}',
      running     smallint     NOT NULL DEFAULT 0 CHECK (running >= 0),
      started_at  timestamptz  NOT NULL DEFAULT now(),
      beat_at     timestamptz  NOT NULL DEFAULT now()
    )
    """,
]


def upgrade() -> None:
    for statement in UPGRADE:
        op.execute(statement)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS mcp.worker_heartbeats")
