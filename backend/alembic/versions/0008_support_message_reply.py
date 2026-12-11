"""support_messages.reply_text/replied_at — статус ответа для журнала IT-поддержки

Заполняются ботом, когда кто-то в служебной группе отвечает на пересланное
обращение (app/bot/handlers.py:support_group_reply). NULL — без ответа.
Нужны экрану «Журнал IT-поддержки» (GET /admin/support-messages, вне
спека15), чтобы показать статус без похода в Telegram.

Эта ревизия только ДОБАВЛЯЕТ — 0001-0007 не трогает.

Revision ID: 0008_support_message_reply
Revises: 0007_can_submit_expenses
Create Date: 2026-09-18
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0008_support_message_reply"
down_revision: str | None = "0007_can_submit_expenses"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("support_messages", sa.Column("reply_text", sa.Text(), nullable=True))
    op.add_column(
        "support_messages",
        sa.Column("replied_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("support_messages", "replied_at")
    op.drop_column("support_messages", "reply_text")
