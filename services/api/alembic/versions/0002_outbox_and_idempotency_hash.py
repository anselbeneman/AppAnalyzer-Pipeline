"""Add transactional outbox and request fingerprint.

Revision ID: 0002_outbox
Revises: 0001_initial
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_outbox"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("applications", sa.Column("request_hash", sa.String(length=64), nullable=True))
    op.create_table(
        "outbox_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("task_id", sa.Integer(), sa.ForeignKey("analysis_tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_type", sa.String(length=80), nullable=False, server_default="analysis.score"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="pending"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("last_error", sa.String(length=240), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.CheckConstraint("attempts >= 0", name="ck_outbox_attempts_nonnegative"),
        sa.CheckConstraint("status IN ('pending', 'processing', 'published')", name="ck_outbox_status"),
    )
    op.create_index("ix_outbox_status_available", "outbox_events", ["status", "available_at"])
    op.create_index("ix_outbox_task_id", "outbox_events", ["task_id"])
    # batch_alter_table keeps this migration compatible with SQLite CI as well
    # as PostgreSQL production.
    with op.batch_alter_table("analysis_tasks") as batch_op:
        batch_op.create_check_constraint(
            "ck_analysis_task_status",
            "status IN ('queued', 'processing', 'completed', 'failed')",
        )
        batch_op.create_check_constraint(
            "ck_analysis_task_attempts_nonnegative",
            "attempt_count >= 0",
        )
        batch_op.create_check_constraint(
            "ck_analysis_task_score_range",
            "score IS NULL OR (score >= 0 AND score <= 100)",
        )


def downgrade() -> None:
    with op.batch_alter_table("analysis_tasks") as batch_op:
        batch_op.drop_constraint("ck_analysis_task_score_range", type_="check")
        batch_op.drop_constraint("ck_analysis_task_attempts_nonnegative", type_="check")
        batch_op.drop_constraint("ck_analysis_task_status", type_="check")
    op.drop_index("ix_outbox_task_id", table_name="outbox_events")
    op.drop_index("ix_outbox_status_available", table_name="outbox_events")
    op.drop_table("outbox_events")
    op.drop_column("applications", "request_hash")
