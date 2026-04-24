"""create leads table

Revision ID: 202604240001
Revises:
Create Date: 2026-04-24 00:01:00.000000
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "202604240001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')

    lead_intent = sa.Enum("HIGH", "MEDIUM", "LOW", name="leadintent")
    lead_status = sa.Enum("NEW", "PROCESSED", "PROCESSING", "QUALIFIED", "REJECTED", name="leadstatus")
    lead_source = sa.Enum("WEBSITE", "REFERRAL", "IMPORT", "API", name="leadsource")

    lead_intent.create(op.get_bind(), checkfirst=True)
    lead_status.create(op.get_bind(), checkfirst=True)
    lead_source.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "leads",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            nullable=False,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=True),
        sa.Column("company", sa.String(length=255), nullable=True),
        sa.Column("source", lead_source, nullable=False),
        sa.Column("status", lead_status, nullable=False, server_default="NEW"),
        sa.Column("intent", lead_intent, nullable=True),
        sa.Column("score", sa.Integer(), nullable=True),
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_leads_status", "leads", ["status"])
    op.create_index("ix_leads_source", "leads", ["source"])


def downgrade() -> None:
    op.drop_index("ix_leads_source", table_name="leads")
    op.drop_index("ix_leads_status", table_name="leads")
    op.drop_table("leads")
    sa.Enum(name="leadintent").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="leadsource").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="leadstatus").drop(op.get_bind(), checkfirst=True)
