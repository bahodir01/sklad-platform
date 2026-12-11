"""IT-поддержка через Telegram-бота: пересылка обращений учителей/работников
в служебную группу и обратная маршрутизация ответа — отдельная функция бота
(app/bot/handlers.py, SupportStates), не часть спека15.

Каждая строка — одно обращение, пересланное в группу. ``group_message_id``
(id сообщения-форварда В ГРУППЕ) — ключ обратной маршрутизации: когда кто-то
в группе отвечает (reply) на это сообщение, бот находит строку по
``group_message_id`` и пересылает текст ответа обратно автору в его личный
чат (``users.telegram_chat_id``). Хранится в БД, а не в памяти процесса —
ответ может прийти спустя дни, в т.ч. после перезапуска процесса (тот же
резон, что и у FSM-состояний диалогов, см. app/bot/states.py).
"""

import datetime as dt

from sqlalchemy import BigInteger, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SupportMessage(Base):
    __tablename__ = "support_messages"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    # id сообщения в служебной группе — уникален в рамках одной группы,
    # используется для сопоставления ответа (reply_to_message.message_id).
    group_message_id: Mapped[int] = mapped_column(BigInteger, nullable=False, unique=True)
    # Заполняются, когда кто-то в группе отвечает на это обращение (см.
    # app/bot/handlers.py:support_group_reply) — NULL, пока без ответа.
    # Журнал (GET /admin/support-messages) использует их, чтобы показать
    # «без ответа» и не заставлять админа открывать Telegram, чтобы узнать.
    reply_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    replied_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
