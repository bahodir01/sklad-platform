"""Сид справочника «Единицы измерения» (units) — М1, ТЗ §3.1

Таблица units была пуста (0001_initial_schema создаёт только схему, без
данных для units — в отличие от cash_desks/integration_settings). Админу
нечем было заполнять «Товары», пока единицы не заведены вручную одна за
другой через UI. Эта миграция сеет стандартный набор единиц, который
покрывает обычный склад (канцтовары, хозтовары, техника, расходники):
штучные, весовые, объёмные, линейные/площадные и упаковочные.

Чисто данные (DML, INSERT) — схему не трогает. ON CONFLICT (code) DO NOTHING:
миграция безопасна при повторном запуске и не трогает единицы, которые
админ мог завести вручную до этой миграции под тем же кодом.

Revision ID: 0010_seed_units
Revises: 0009_user_language
Create Date: 2026-10-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert as pg_insert

from alembic import op

revision: str = "0010_seed_units"
down_revision: str | None = "0009_user_language"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# (code, name) — code уникален (units.code UNIQUE, String(16)), name — String(100).
UNITS: list[tuple[str, str]] = [
    # Штучные
    ("шт", "Штука"),
    ("компл", "Комплект"),
    ("наб", "Набор"),
    ("пар", "Пара"),
    # Упаковочные
    ("уп", "Упаковка"),
    ("кор", "Коробка"),
    ("пач", "Пачка"),
    ("рул", "Рулон"),
    ("лист", "Лист"),
    ("бан", "Банка"),
    ("бут", "Бутылка"),
    # Вес
    ("г", "Грамм"),
    ("кг", "Килограмм"),
    ("т", "Тонна"),
    # Объём
    ("мл", "Миллилитр"),
    ("л", "Литр"),
    ("м3", "Кубический метр"),
    # Длина/площадь
    ("мм", "Миллиметр"),
    ("см", "Сантиметр"),
    ("м", "Метр"),
    ("км", "Километр"),
    ("м2", "Квадратный метр"),
]


units_table = sa.table(
    "units",
    sa.column("code", sa.String),
    sa.column("name", sa.String),
    sa.column("is_active", sa.Boolean),
)


def upgrade() -> None:
    conn = op.get_bind()
    rows = [{"code": code, "name": name, "is_active": True} for code, name in UNITS]
    stmt = pg_insert(units_table).values(rows).on_conflict_do_nothing(index_elements=["code"])
    conn.execute(stmt)


def downgrade() -> None:
    conn = op.get_bind()
    codes = [code for code, _ in UNITS]
    conn.execute(units_table.delete().where(units_table.c.code.in_(codes)))
