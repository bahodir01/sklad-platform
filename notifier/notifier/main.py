"""HTTP API сервиса автопересылки в Telegram-группы (управляется из админ-панели платформы).

Главное — автоматическая пересылка (notifier/poller.py): что пишут боту в
личку, бот сам копирует во все свои группы. API управляет ботами, группами и
списком разрешённых отправителей.

Запуск: uvicorn notifier.main:app --host 0.0.0.0 --port 8090
Все /api/* требуют заголовок X-Admin-Token (= NOTIFIER_ADMIN_TOKEN).
"""

import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request, status
from pydantic import BaseModel, Field

from notifier.config import Settings, load_settings
from notifier.poller import PollerManager
from notifier.storage import Bot, Conflict, Group, NotFound, Storage
from notifier.telegram import TelegramClient, TelegramError



# ── схемы ───────────────────────────────────────────────────────────
class BotIn(BaseModel):
    token: str = Field(min_length=20, max_length=100, pattern=r"^\d+:[\w-]+$")
    name: str | None = Field(default=None, max_length=100)
    allowed_user_ids: list[int] = Field(default_factory=list, description="Пусто — писать боту может любой")


class BotPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    allowed_user_ids: list[int] | None = None


class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)


class CategoryOut(BaseModel):
    id: str
    name: str


class BotOut(BaseModel):
    id: str
    name: str
    username: str
    token_masked: str
    allowed_user_ids: list[int]
    categories: list[CategoryOut] = Field(description="Типы проблем; пусто — бот не спрашивает тип")
    status: str = Field(description="starting | running | error | stopped")
    last_error: str | None


class GroupIn(BaseModel):
    bot_id: str
    chat_id: int | str = Field(description="Числовой id (-100…) или @username публичной группы/канала")
    title: str | None = Field(default=None, max_length=200)


class GroupOut(BaseModel):
    id: str
    title: str
    chat_id: int
    bot_id: str


class DiscoveredChat(BaseModel):
    chat_id: int
    title: str
    type: str
    already_added: bool


def _mask(token: str) -> str:
    bot_num, _, secret = token.partition(":")
    return f"{bot_num}:{secret[:3]}…{secret[-3:]}"


def _bot_out(b: Bot, pollers: PollerManager) -> BotOut:
    st = pollers.status(b.id)
    return BotOut(
        id=b.id,
        name=b.name,
        username=b.username,
        token_masked=_mask(b.token),
        allowed_user_ids=b.allowed_user_ids,
        categories=[CategoryOut(id=c.id, name=c.name) for c in b.categories],
        status=st.state,
        last_error=st.last_error,
    )


def _group_out(g: Group) -> GroupOut:
    return GroupOut(id=g.id, title=g.title, chat_id=g.chat_id, bot_id=g.bot_id)


# ── сборка приложения ───────────────────────────────────────────────
def create_app(
    settings: Settings | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    *,
    start_pollers: bool = True,
) -> FastAPI:
    settings = settings or load_settings()
    if not settings.admin_token:
        raise RuntimeError("NOTIFIER_ADMIN_TOKEN не задан — сервис не стартует без защиты API")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with httpx.AsyncClient(timeout=15, transport=transport) as http:
            app.state.tg = TelegramClient(settings.telegram_api_base, http)
            app.state.pollers = PollerManager(app.state.storage, app.state.tg)
            app.state.start_pollers = start_pollers
            if start_pollers:
                app.state.pollers.sync()
            try:
                yield
            finally:
                await app.state.pollers.stop_all()

    app = FastAPI(title="Group Notifier", version="1.0.0", lifespan=lifespan, docs_url="/docs")
    app.state.storage = Storage(settings.data_file)

    def require_token(x_admin_token: Annotated[str | None, Header()] = None) -> None:
        if not x_admin_token or not secrets.compare_digest(x_admin_token, settings.admin_token):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Неверный X-Admin-Token")

    def storage(request: Request) -> Storage:
        return request.app.state.storage

    def tg(request: Request) -> TelegramClient:
        return request.app.state.tg

    def pollers(request: Request) -> PollerManager:
        return request.app.state.pollers

    Store = Annotated[Storage, Depends(storage)]
    Tg = Annotated[TelegramClient, Depends(tg)]
    Pollers = Annotated[PollerManager, Depends(pollers)]

    def resync(request: Request) -> None:
        # Бот добавлен/удалён — запускаем/гасим его polling без рестарта.
        if request.app.state.start_pollers:
            request.app.state.pollers.sync()

    api = APIRouter(prefix="/api", dependencies=[Depends(require_token)])

    def _get_or_404(fn, *args):  # noqa: ANN001, ANN202
        try:
            return fn(*args)
        except NotFound as exc:
            raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc

    # ── боты ────────────────────────────────────────────────────────
    @api.get("/bots", response_model=list[BotOut])
    async def list_bots(store: Store, pm: Pollers) -> list[BotOut]:
        return [_bot_out(b, pm) for b in store.list_bots()]

    @api.post("/bots", response_model=BotOut, status_code=201)
    async def add_bot(body: BotIn, store: Store, client: Tg, pm: Pollers, request: Request) -> BotOut:
        # Токен проверяем у Telegram до сохранения — мусор в хранилище не попадёт.
        try:
            me = await client.get_me(body.token)
        except TelegramError as exc:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Токен не принят Telegram: {exc.description}") from exc
        try:
            bot = await store.add_bot(
                name=body.name or me.get("first_name") or me["username"],
                token=body.token,
                username=me["username"],
                allowed_user_ids=body.allowed_user_ids,
            )
        except Conflict as exc:
            raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
        resync(request)
        return _bot_out(bot, pm)

    @api.patch("/bots/{bot_id}", response_model=BotOut)
    async def update_bot(bot_id: str, body: BotPatch, store: Store, pm: Pollers) -> BotOut:
        try:
            bot = await store.update_bot(bot_id, name=body.name, allowed_user_ids=body.allowed_user_ids)
        except NotFound as exc:
            raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
        return _bot_out(bot, pm)

    # ── типы проблем бота ───────────────────────────────────────────
    @api.post("/bots/{bot_id}/categories", response_model=CategoryOut, status_code=201)
    async def add_category(bot_id: str, body: CategoryIn, store: Store) -> CategoryOut:
        if not body.name.strip():
            raise HTTPException(422, "Nomi bo'sh bo'lmasin")
        try:
            cat = await store.add_category(bot_id, body.name)
        except NotFound as exc:
            raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
        except Conflict as exc:
            raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
        return CategoryOut(id=cat.id, name=cat.name)

    @api.delete("/bots/{bot_id}/categories/{category_id}", status_code=204)
    async def delete_category(bot_id: str, category_id: str, store: Store) -> None:
        try:
            await store.delete_category(bot_id, category_id)
        except NotFound as exc:
            raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc

    @api.delete("/bots/{bot_id}", status_code=204)
    async def delete_bot(bot_id: str, store: Store, request: Request) -> None:
        try:
            await store.delete_bot(bot_id)
        except NotFound as exc:
            raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
        resync(request)

    @api.get("/bots/{bot_id}/discover", response_model=list[DiscoveredChat])
    async def discover(bot_id: str, store: Store) -> list[DiscoveredChat]:
        # Группы копит сам poller из апдейтов (бота добавили / в группе
        # написали). getUpdates здесь вызывать нельзя — его уже держит poller.
        bot = _get_or_404(store.get_bot, bot_id)
        added = {g.chat_id for g in store.list_groups(bot_id)}
        return [
            DiscoveredChat(chat_id=c.chat_id, title=c.title, type=c.type, already_added=c.chat_id in added)
            for c in bot.seen_chats
        ]

    # ── группы ──────────────────────────────────────────────────────
    @api.get("/groups", response_model=list[GroupOut])
    async def list_groups(store: Store) -> list[GroupOut]:
        return [_group_out(g) for g in store.list_groups()]

    @api.post("/groups", response_model=GroupOut, status_code=201)
    async def add_group(body: GroupIn, store: Store, client: Tg) -> GroupOut:
        bot = _get_or_404(store.get_bot, body.bot_id)
        # getChat подтверждает, что бот реально состоит в группе, и даёт
        # канонический числовой chat_id (если передали @username).
        try:
            chat = await client.get_chat(bot.token, body.chat_id)
        except TelegramError as exc:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f"Бот не видит эту группу (добавьте его в группу): {exc.description}",
            ) from exc
        try:
            group = await store.add_group(title=body.title or chat.title, chat_id=chat.chat_id, bot_id=bot.id)
        except Conflict as exc:
            raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
        return _group_out(group)

    @api.delete("/groups/{group_id}", status_code=204)
    async def delete_group(group_id: str, store: Store) -> None:
        try:
            await store.delete_group(group_id)
        except NotFound as exc:
            raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc

    app.include_router(api)

    @app.get("/health", include_in_schema=False)
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


def __getattr__(name: str):  # noqa: ANN202
    # Ленивое создание `app` для uvicorn: импорт модуля в тестах не требует env.
    if name == "app":
        return create_app()
    raise AttributeError(name)
