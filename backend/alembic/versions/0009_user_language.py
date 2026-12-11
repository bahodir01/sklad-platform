"""users.language — вне спека15: язык интерфейса (сайт/бот/ошибки API)

Enum user_language (ru | uz), NOT NULL DEFAULT 'ru' — у всех существующих
пользователей поведение не меняется. Задаёт админ («Пользователи») или сам
сотрудник (PATCH /auth/me). uz — узбекский лотин алифбосида (не кирилл).

Эта ревизия только ДОБАВЛЯЕТ — 0001-0008 не трогает.

Revision ID: 0009_user_language
Revises: 0008_support_message_reply
Create Date: 2026-09-21
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0009_user_language"
down_revision: str | None = "0008_support_message_reply"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ENUM_NAME = "user_language"


def upgrade() -> None:
    user_language = sa.Enum("ru", "uz", name=_ENUM_NAME)
    user_language.create(op.get_bind(), checkfirst=True)
    op.add_column(
        "users",
        sa.Column(
            "language",
            user_language,
            nullable=False,
            server_default="ru",
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "language")
    sa.Enum(name=_ENUM_NAME).drop(op.get_bind(), checkfirst=True)
