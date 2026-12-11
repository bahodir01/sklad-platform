"""Сервис М7 «Интеграции» (спека15 §5а): проверка и сохранение внешних ключей.

  telegram:  проверяется вызовом Telegram Bot API `getMe` ПЕРЕД сохранением —
             невалидный токен НЕ сохраняется, ошибка Telegram видна пользователю
             как есть (422). При успехе display_name = username бота из ответа.
  ai_search: полноценный вызов Google Gemini на этом этапе НЕ обязателен (по
             прямому указанию спеки) — лёгкая проверка формата ключа (непустая
             строка разумной длины, без привязки к конкретному вендорскому
             префиксу — провайдер менялся, см. .feature-dev/15f-gemini-swap.md).
             Реальный вызов делает modules/ai/service.py при первом
             использовании поиска (спека15 §3a).

Транзакция открывается и коммитится здесь (архитектура §2 — «сервис коммитит,
когда бизнес-инвариант целостен»), роутер только вызывает сервис.

Секрет НИКОГДА не логируется. Тексты ошибок ниже собраны из description/
класса исключения httpx — сам токен/ключ в них не попадает ни в одной ветке.
"""

import re
from typing import Final

import httpx
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, ValidationError
from app.modules.admin.models import IntegrationSetting, PrintSettings
from app.modules.admin.schemas import IntegrationRead, PrintSettingsUpdate
from app.shared.crypto import decrypt_secret, encrypt_secret

ALLOWED_KINDS: Final[frozenset[str]] = frozenset({"telegram", "ai_search"})
_TELEGRAM_API_TIMEOUT_SECONDS: Final[float] = 10.0
# IT-поддержка бота (вне спека15): support_group_chat_id имеет смысл только
# для kind='telegram' — единственный kind, у которого есть Telegram-бот.
_SUPPORT_GROUP_KIND: Final[str] = "telegram"
# Требование спеки §5а: ключ ИИ-поиска — облегчённая проверка формата, без
# реального вызова. Провайдер менялся (Anthropic → Google Gemini, см.
# .feature-dev/15f-gemini-swap.md) — жёсткую привязку к вендорскому префиксу
# ("sk-ant-...") намеренно убрали: ключи Google AI Studio обычно начинаются
# с "AIza", но это не документированный контракт, на который стоит жёстко
# полагаться как на единственно верный. Вместо префикса — мягкая проверка
# длины: достаточно, чтобы отсечь пустой/обрезанный ввод, не будучи излишне
# строгой к конкретному формату ключа.
_AI_SEARCH_KEY_MIN_LEN: Final[int] = 20


# Username Telegram-бота: 5–32 символа, латиница/цифры/_, начинается с буквы,
# у ботов обязательно оканчивается на "bot" (core.telegram.org/bots/features).
_BOT_USERNAME_RE: Final = re.compile(r"^[A-Za-z][A-Za-z0-9_]{3,30}[Bb][Oo][Tt]$")
_TME_PREFIXES: Final = ("https://t.me/", "http://t.me/", "t.me/", "https://telegram.me/")


def normalize_telegram_bot_link(value: str | None) -> str | None:
    """«@kampus_bot» / «kampus_bot» / «https://t.me/kampus_bot» →
    «https://t.me/kampus_bot». Пусто → None. Иначе — ValidationError с
    готовым текстом для тостера."""
    raw = (value or "").strip()
    if not raw:
        return None
    for prefix in _TME_PREFIXES:
        if raw.lower().startswith(prefix):
            raw = raw[len(prefix):]
            break
    username = raw.removeprefix("@").split("?")[0].strip("/")
    if not _BOT_USERNAME_RE.fullmatch(username):
        raise ValidationError(
            "Укажите username бота (например, @kampus_servis_bot) или ссылку https://t.me/…"
        )
    return f"https://t.me/{username}"


def mask_secret(kind: str, plain: str) -> str:
    """`123456:AAE••••1234` (telegram, формат `<bot_id>:<token>`) /
    `AIzaSyF••••ab12` (ai_search и любой другой kind без двоеточия).

    Секрет никогда не возвращается целиком: видна только служебная часть
    (bot_id/префикс) и последние 4 символа — достаточно, чтобы админ отличил
    один сохранённый ключ от другого, не восстанавливая исходное значение.
    """
    if not plain:
        return ""
    if kind == "telegram" and ":" in plain:
        bot_id, _, token = plain.partition(":")
        head = token[:3]
        tail = token[-4:] if len(token) >= 4 else token
        return f"{bot_id}:{head}••••{tail}"
    head_len = min(7, max(len(plain) - 4, 0))
    head = plain[:head_len]
    tail = plain[-4:] if len(plain) >= 4 else plain
    return f"{head}••••{tail}"


class IntegrationService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _get(self, kind: str) -> IntegrationSetting:
        if kind not in ALLOWED_KINDS:
            raise NotFoundError("Интеграция", kind)
        setting = await self._session.scalar(
            select(IntegrationSetting).where(IntegrationSetting.kind == kind)
        )
        if setting is None:
            # Обе строки сеет миграция 0004 — сюда дойти в норме не должны,
            # но не полагаемся на это молча (напр. БД без сида в тестах).
            raise NotFoundError("Интеграция", kind)
        return setting

    @staticmethod
    def _to_read(setting: IntegrationSetting) -> IntegrationRead:
        masked = None
        if setting.secret_encrypted:
            plain = decrypt_secret(setting.secret_encrypted)
            masked = mask_secret(setting.kind, plain)
        return IntegrationRead(
            kind=setting.kind,
            display_name=setting.display_name,
            is_enabled=setting.is_enabled,
            updated_at=setting.updated_at,
            masked_secret=masked,
            support_group_chat_id=setting.support_group_chat_id,
            kampus_service_link=setting.kampus_service_link,
        )

    async def list_all(self) -> list[IntegrationRead]:
        rows = (
            await self._session.scalars(select(IntegrationSetting).order_by(IntegrationSetting.kind))
        ).all()
        return [self._to_read(row) for row in rows]

    async def update_secret(self, kind: str, secret: str, *, admin_id: int) -> IntegrationRead:
        setting = await self._get(kind)
        secret = secret.strip()
        if not secret:
            raise ValidationError("Секрет не может быть пустым")

        if kind == "telegram":
            display_name = await _verify_telegram_token(secret)
        else:  # ai_search — единственный оставшийся kind из ALLOWED_KINDS
            display_name = _verify_ai_search_key(secret)

        setting.secret_encrypted = encrypt_secret(secret)
        setting.display_name = display_name
        setting.is_enabled = True
        setting.updated_by = admin_id
        await self._commit()
        await self._session.refresh(setting)
        return self._to_read(setting)

    async def get_active_secret(self, kind: str) -> str | None:
        """Расшифрованный секрет ВКЛЮЧЁННОЙ интеграции — для внутренних
        сервисных вызовов (напр. modules/ai/service.py, спека15 §3a), НЕ
        HTTP-эндпоинт и нигде не сериализуется в ответ API.

        ``None`` при любой причине недоступности (kind не из ALLOWED_KINDS,
        строки нет, is_enabled=false, секрет пуст, расшифровка не удалась) —
        вызывающий код трактует это как «функция сейчас не работает», не как
        ошибку (спека15 §3a: «is_enabled=false → сразу [] без ошибки»).
        """
        if kind not in ALLOWED_KINDS:
            return None
        setting = await self._session.scalar(
            select(IntegrationSetting).where(IntegrationSetting.kind == kind)
        )
        if setting is None or not setting.is_enabled or not setting.secret_encrypted:
            return None
        try:
            return decrypt_secret(setting.secret_encrypted)
        except ValueError:
            return None

    async def update_support_group_chat_id(
        self, chat_id: int | None, *, admin_id: int
    ) -> IntegrationRead:
        """IT-поддержка бота (вне спека15): chat_id служебной группы для
        форвардинга обращений (app/bot/handlers.py). Всегда пишет строку
        kind='telegram' — единственный kind, у которого есть бот; ``chat_id
        =None`` очищает значение (кнопка в боте вернётся к «не настроено»)."""
        setting = await self._get(_SUPPORT_GROUP_KIND)
        setting.support_group_chat_id = chat_id
        setting.updated_by = admin_id
        await self._commit()
        await self._session.refresh(setting)
        return self._to_read(setting)

    async def get_support_group_chat_id(self) -> int | None:
        """Для внутренних вызовов бота (app/bot/handlers.py) — НЕ HTTP-эндпоинт.
        ``None``, если не задано (сид-строка) — вызывающий код трактует это
        как «функция сейчас не настроена», не как ошибку."""
        setting = await self._session.scalar(
            select(IntegrationSetting).where(IntegrationSetting.kind == _SUPPORT_GROUP_KIND)
        )
        return setting.support_group_chat_id if setting is not None else None

    async def update_kampus_service_link(
        self, link: str | None, *, admin_id: int
    ) -> IntegrationRead:
        """Кнопка «Kampus service» в меню бота: ссылка на отдельный бот.
        Принимает @username / username / https://t.me/<bot>, хранит ссылку.
        Пусто/None — кнопку убрать."""
        setting = await self._get(_SUPPORT_GROUP_KIND)
        setting.kampus_service_link = normalize_telegram_bot_link(link)
        setting.updated_by = admin_id
        await self._commit()
        await self._session.refresh(setting)
        return self._to_read(setting)

    async def get_kampus_service_link(self) -> str | None:
        """Для бота (app/bot/handlers.py) — НЕ HTTP-эндпоинт. Читается на
        каждый показ меню: смена ссылки в админке подхватывается без
        рестарта бота."""
        setting = await self._session.scalar(
            select(IntegrationSetting).where(IntegrationSetting.kind == _SUPPORT_GROUP_KIND)
        )
        return setting.kampus_service_link if setting is not None else None

    async def disable(self, kind: str, *, admin_id: int) -> IntegrationRead:
        """Гасит интеграцию. Секрет НЕ стирается — повторный PUT включит заново
        без пересохранения ключа (спека15 §5а: «для telegram — останавливает
        polling; для ai_search — поиск товара просто пропускает шаг 2»)."""
        setting = await self._get(kind)
        setting.is_enabled = False
        setting.updated_by = admin_id
        await self._commit()
        await self._session.refresh(setting)
        return self._to_read(setting)

    async def _commit(self) -> None:
        try:
            await self._session.commit()
        except IntegrityError:
            await self._session.rollback()
            raise


async def _verify_telegram_token(token: str) -> str:
    """Telegram Bot API `getMe`. Возвращает username бота или бросает
    ValidationError (→ 422) с текстом ошибки Telegram — токен при этом
    НЕ сохраняется (вызывается ДО setting.secret_encrypted = ...)."""
    url = f"https://api.telegram.org/bot{token}/getMe"
    try:
        async with httpx.AsyncClient(timeout=_TELEGRAM_API_TIMEOUT_SECONDS) as client:
            response = await client.get(url)
    except httpx.HTTPError as exc:
        # Текст исключения httpx не содержит токен в safe-варианте (только
        # класс ошибки: TimeoutException/ConnectError и т.п.) — секрет не утечёт в лог/ответ.
        raise ValidationError(
            f"Telegram API недоступен ({exc.__class__.__name__}). "
            f"Проверьте соединение и повторите"
        ) from exc

    try:
        body = response.json()
    except ValueError as exc:
        raise ValidationError("Telegram API вернул нераспознаваемый ответ") from exc

    if not body.get("ok"):
        description = body.get("description", "неизвестная ошибка")
        raise ValidationError(f"Telegram отклонил токен: {description}")

    result = body.get("result") or {}
    username = result.get("username")
    if not username:
        raise ValidationError("Telegram не вернул username бота")
    return str(username)


def _verify_ai_search_key(secret: str) -> str:
    """Облегчённая проверка формата ключа Google Gemini (спека15 §5а) — без
    реального тестового вызова API на этом этапе. Мягкая проверка (длина),
    без привязки к конкретному вендорскому префиксу — см. комментарий у
    ``_AI_SEARCH_KEY_MIN_LEN``."""
    if len(secret) < _AI_SEARCH_KEY_MIN_LEN:
        raise ValidationError(
            "Похоже, это не ключ API — ключ слишком короткий"
        )
    return "Google Gemini"


class PrintSettingsService:
    """Реквизиты печатных бланков — одна строка print_settings (id = 1)."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self) -> PrintSettings:
        return await self._session.get(PrintSettings, 1)

    async def update(self, payload: PrintSettingsUpdate, *, admin_id: int) -> PrintSettings:
        ps = await self.get()
        for field, value in payload.model_dump().items():
            setattr(ps, field, value.strip())
        ps.updated_by = admin_id
        await self._session.commit()
        await self._session.refresh(ps)
        return ps
