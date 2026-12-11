"""Pydantic-схемы IT-поддержки бота (вне спека15, не часть 02-contract.json).

Только чтение: обращение создаёт бот (app/bot/logic.py:create_support_message),
через HTTP ничего не создаётся и не правится — этот модуль отдаёт админу
журнал «кто/когда обратился, что ответили» (GET /admin/support-messages).
"""

import datetime as dt

from pydantic import BaseModel


class SupportMessageRead(BaseModel):
    __contract_table__ = None

    id: int
    user_id: int
    # Денормализовано сервисом (JOIN users) — журналу нужно имя, не только id.
    user_full_name: str
    message_text: str
    group_message_id: int
    reply_text: str | None
    replied_at: dt.datetime | None
    created_at: dt.datetime
