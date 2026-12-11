"""print_settings — реквизиты печатных бланков, редактируемые из админ-панели

Шапка бланков («кому / от кого») и строка подписи раньше жили в config
(ORG_* в .env) и менялись только правкой конфига с перезапуском сервера.
Теперь — одна строка в БД (CHECK id = 1), правится на экране «Реквизиты
бланков». Засевается теми же значениями, что стояли в config.

Revision ID: 0012_print_settings
Revises: 0011_unified_cash_desk
Create Date: 2026-10-20
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0012_print_settings"
down_revision: str | None = "0011_unified_cash_desk"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    table = op.create_table(
        "print_settings",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("addressee_line1", sa.String(255), nullable=False),
        sa.Column("addressee_line2", sa.String(255), nullable=False),
        sa.Column("sender_line1", sa.String(255), nullable=False),
        sa.Column("sender_line2", sa.String(255), nullable=False),
        sa.Column("signer_position", sa.String(255), nullable=False),
        sa.Column("signer_name", sa.String(255), nullable=False),
        sa.Column("updated_by", sa.BigInteger(), nullable=True),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.ForeignKeyConstraint(["updated_by"], ["users.id"], ondelete="RESTRICT"),
        sa.CheckConstraint("id = 1", name="ck_print_settings_singleton"),
    )
    op.bulk_insert(
        table,
        [
            {
                "id": 1,
                "addressee_line1": "Andijon davlat universiteti",
                "addressee_line2": "rektori A.A.Yo‘ldoshevga",
                "sender_line1": "Xo‘jalik bo‘limi mudiri",
                "sender_line2": "B.B.Umarovadan",
                "signer_position": "Xo‘jalik bo‘limi mudiri",
                "signer_name": "B.B.Umarova",
            }
        ],
    )


def downgrade() -> None:
    op.drop_table("print_settings")
