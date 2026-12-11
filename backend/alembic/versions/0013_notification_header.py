"""notifications: своя шапка бланка «кому / от кого» у каждого уведомления

Четыре строки шапки переезжают из общих реквизитов (print_settings) в само
уведомление: при создании подставляются из реквизитов, дальше правятся в форме
уведомления. Существующие уведомления заполняются текущими реквизитами, после
чего колонки становятся NOT NULL.

Revision ID: 0013_notification_header
Revises: 0012_print_settings
Create Date: 2026-10-20
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0013_notification_header"
down_revision: str | None = "0012_print_settings"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

COLUMNS = ("addressee_line1", "addressee_line2", "sender_line1", "sender_line2")


def upgrade() -> None:
    for col in COLUMNS:
        op.add_column("notifications", sa.Column(col, sa.String(255), nullable=True))
    op.execute(
        "UPDATE notifications n SET "
        + ", ".join(f"{c} = ps.{c}" for c in COLUMNS)
        + " FROM print_settings ps WHERE ps.id = 1"
    )
    for col in COLUMNS:
        op.alter_column("notifications", col, nullable=False)


def downgrade() -> None:
    for col in reversed(COLUMNS):
        op.drop_column("notifications", col)
