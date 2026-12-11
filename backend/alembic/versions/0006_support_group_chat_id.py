"""integration_settings.support_group_chat_id — IT-поддержка бота (вне спека15)

Только для kind='telegram': chat_id служебной группы, куда бот пересылает
обращения учителей/работников (app/bot/handlers.py, SupportStates). НЕ
секрет (id группы виден любому её участнику) — обычная колонка рядом с
is_enabled/display_name, не secret_encrypted. Настраивается тем же экраном
«Интеграции» (PUT /admin/integrations/telegram/support-group).

Эта ревизия только ДОБАВЛЯЕТ — 0001-0005 не трогает.

Revision ID: 0006_support_group_chat_id
Revises: 0005_support_messages
Create Date: 2026-09-17
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0006_support_group_chat_id"
down_revision: str | None = "0005_support_messages"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "integration_settings",
        sa.Column("support_group_chat_id", sa.BigInteger(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("integration_settings", "support_group_chat_id")
