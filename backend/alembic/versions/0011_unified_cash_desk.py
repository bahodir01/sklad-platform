"""Единая касса: две кассы (teacher, worker) сливаются в одну (main)

Решение заказчика: деньги учителей и работников больше не разделяются — один
баланс, все приходы и расходы проводятся по одной кассе. users.category
остаётся (INV-9, фильтр в отчётах), но кассу больше не определяет.

Слияние без потери данных: приходы/расходы кассы worker переносятся на кассу
teacher, её баланс прибавляется, строка worker удаляется. Затем enum
cash_desk_type пересоздаётся с единственным значением 'main' — так вторую кассу
нельзя завести даже по ошибке (type UNIQUE + один допустимый тип).

Revision ID: 0011_unified_cash_desk
Revises: 0010_seed_units
Create Date: 2026-10-16
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0011_unified_cash_desk"
down_revision: str | None = "0010_seed_units"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        DECLARE
            keep_id bigint;
            drop_id bigint;
        BEGIN
            SELECT id INTO keep_id FROM cash_desks WHERE type = 'teacher';
            SELECT id INTO drop_id FROM cash_desks WHERE type = 'worker';
            IF keep_id IS NOT NULL AND drop_id IS NOT NULL THEN
                UPDATE money_income  SET cash_desk_id = keep_id WHERE cash_desk_id = drop_id;
                UPDATE money_expense SET cash_desk_id = keep_id WHERE cash_desk_id = drop_id;
                UPDATE cash_desks
                   SET balance = balance + (SELECT balance FROM cash_desks WHERE id = drop_id)
                 WHERE id = keep_id;
                DELETE FROM cash_desks WHERE id = drop_id;
            END IF;
        END $$;
        """
    )
    op.execute("CREATE TYPE cash_desk_type_new AS ENUM ('main')")
    op.execute(
        "ALTER TABLE cash_desks ALTER COLUMN type TYPE cash_desk_type_new "
        "USING 'main'::cash_desk_type_new"
    )
    op.execute("DROP TYPE cash_desk_type")
    op.execute("ALTER TYPE cash_desk_type_new RENAME TO cash_desk_type")
    # На случай пустой таблицы (свежая БД без сид-касс) — касса должна быть.
    op.execute(
        "INSERT INTO cash_desks (type, balance) "
        "SELECT 'main', 0 WHERE NOT EXISTS (SELECT 1 FROM cash_desks)"
    )


def downgrade() -> None:
    # История не делится обратно по категориям — всё остаётся на кассе teacher,
    # касса worker восстанавливается пустой.
    op.execute("CREATE TYPE cash_desk_type_old AS ENUM ('teacher', 'worker')")
    op.execute(
        "ALTER TABLE cash_desks ALTER COLUMN type TYPE cash_desk_type_old "
        "USING 'teacher'::cash_desk_type_old"
    )
    op.execute("DROP TYPE cash_desk_type")
    op.execute("ALTER TYPE cash_desk_type_old RENAME TO cash_desk_type")
    op.execute("INSERT INTO cash_desks (type, balance) VALUES ('worker', 0)")
