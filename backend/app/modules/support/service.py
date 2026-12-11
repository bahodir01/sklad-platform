"""Журнал IT-поддержки (вне спека15) — только чтение для admin.

Пишет сюда только бот (app/bot/logic.py). Этот сервис — read-only проекция
support_messages + JOIN users (для имени) в SupportMessageRead.
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import User
from app.modules.support.models import SupportMessage
from app.modules.support.schemas import SupportMessageRead
from app.shared.pagination import PageParams


class SupportMessagesService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list(self, params: PageParams) -> tuple[list[SupportMessageRead], int]:
        base = select(SupportMessage.id).join(User, User.id == SupportMessage.user_id)
        total = await self._session.scalar(select(func.count()).select_from(base.subquery()))

        stmt = (
            select(SupportMessage, User.full_name)
            .join(User, User.id == SupportMessage.user_id)
            .order_by(SupportMessage.created_at.desc())
            .offset(params.offset)
            .limit(params.limit)
        )
        rows = await self._session.execute(stmt)
        items = [
            SupportMessageRead(
                id=row.SupportMessage.id,
                user_id=row.SupportMessage.user_id,
                user_full_name=row.full_name,
                message_text=row.SupportMessage.message_text,
                group_message_id=row.SupportMessage.group_message_id,
                reply_text=row.SupportMessage.reply_text,
                replied_at=row.SupportMessage.replied_at,
                created_at=row.SupportMessage.created_at,
            )
            for row in rows
        ]
        return items, int(total or 0)
