"""Роутер журнала IT-поддержки (вне спека15). Только admin, только чтение —
обращение создаёт бот (app/bot/logic.py), не HTTP."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import require_admin
from app.modules.auth.models import User
from app.modules.support.schemas import SupportMessageRead
from app.modules.support.service import SupportMessagesService
from app.shared.pagination import Page, PageParamsDep

router = APIRouter(prefix="/support-messages", tags=["support"])


@router.get(
    "",
    response_model=Page[SupportMessageRead],
    summary="Журнал обращений IT-поддержки (admin, только чтение)",
)
async def list_support_messages(
    params: PageParamsDep,
    _admin: User = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
) -> Page[SupportMessageRead]:
    items, total = await SupportMessagesService(session).list(params)
    return Page.build(items, total, params)
