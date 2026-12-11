"""integration_settings.kampus_service_link — кнопка «Kampus service» в боте

Только для kind='telegram': ссылка https://t.me/<bot> на отдельный бот
«Kampus service» (сервис notifier/, без связи с БД платформы). Telegram-бот
платформы показывает в главном меню кнопку с этой ссылкой; NULL — кнопки
нет. НЕ секрет — обычная колонка, как support_group_chat_id (0006).
Настраивается экраном «Интеграции»
(PUT /admin/integrations/telegram/kampus-service).

Эта ревизия только ДОБАВЛЯЕТ — предыдущие не трогает.

Revision ID: 0014_kampus_service_link
Revises: 0013_notification_header
Create Date: 2026-12-07
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0014_kampus_service_link"
down_revision: str | None = "0013_notification_header"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "integration_settings",
        sa.Column("kampus_service_link", sa.String(length=255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("integration_settings", "kampus_service_link")
