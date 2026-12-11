"""IT-поддержка через Telegram-бота: пересылка обращений в служебную группу

support_messages — одна строка на обращение, пересланное ботом в служебную
Telegram-группу (chat_id группы — app.core.config.settings, не БД: не секрет,
задаётся через .env). group_message_id — id сообщения-форварда В ГРУППЕ,
уникален: ключ обратной маршрутизации ответа (reply в группе → бот находит
строку по group_message_id → пересылает автору в его личный чат).

Эта ревизия только ДОБАВЛЯЕТ — 0001-0004 не трогает.

Revision ID: 0005_support_messages
Revises: 0004_telegram_bot
Create Date: 2026-09-17
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0005_support_messages"
down_revision: str | None = "0004_telegram_bot"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "support_messages",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("message_text", sa.Text(), nullable=False),
        sa.Column("group_message_id", sa.BigInteger(), nullable=False, unique=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
    )
    op.create_index("ix_support_messages_user_id", "support_messages", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_support_messages_user_id", table_name="support_messages")
    op.drop_table("support_messages")
