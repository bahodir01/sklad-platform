"""users.can_submit_expenses — точечный запрет расхода денег отдельным сотрудникам

Не по роли/категории (у ВСЕХ teacher/worker сейчас одинаковый доступ к
«Расход денег» — общая касса на категорию, cash/models.py), а по конкретному
человеку: админ хочет разрешить одним сотрудникам оформлять расход, а другим
из той же категории — нет. NOT NULL DEFAULT true — у всех существующих
пользователей поведение не меняется, админ выключает точечно.

Эта ревизия только ДОБАВЛЯЕТ — 0001-0006 не трогает.

Revision ID: 0007_can_submit_expenses
Revises: 0006_support_group_chat_id
Create Date: 2026-09-17
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0007_can_submit_expenses"
down_revision: str | None = "0006_support_group_chat_id"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "can_submit_expenses",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "can_submit_expenses")
