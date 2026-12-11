"""Тонкий клиент Telegram Bot API (только то, что нужно сервису)."""

from dataclasses import dataclass
from typing import Any

import httpx

# Long-poll getUpdates: Telegram держит запрос до LONG_POLL_SECONDS, HTTP-таймаут
# должен быть заметно больше, иначе каждый пустой цикл заканчивался бы ошибкой.
LONG_POLL_SECONDS = 25


class TelegramError(Exception):
    def __init__(
        self,
        description: str,
        *,
        error_code: int | None = None,
        migrate_to_chat_id: int | None = None,
        retry_after: int | None = None,
    ) -> None:
        super().__init__(description)
        self.description = description
        self.error_code = error_code
        self.migrate_to_chat_id = migrate_to_chat_id
        self.retry_after = retry_after


@dataclass
class ChatInfo:
    chat_id: int
    title: str
    type: str


class TelegramClient:
    def __init__(self, api_base: str, http: httpx.AsyncClient) -> None:
        self._base = api_base.rstrip("/")
        self._http = http

    async def _call(
        self, token: str, method: str, payload: dict[str, Any] | None = None, timeout: float | None = None
    ) -> Any:
        kwargs: dict[str, Any] = {"json": payload or {}}
        if timeout is not None:
            kwargs["timeout"] = timeout
        try:
            resp = await self._http.post(f"{self._base}/bot{token}/{method}", **kwargs)
        except httpx.HTTPError as exc:
            raise TelegramError(f"Нет связи с Telegram: {exc.__class__.__name__}") from exc
        try:
            data = resp.json()
        except ValueError as exc:
            raise TelegramError(f"Некорректный ответ Telegram (HTTP {resp.status_code})") from exc
        if not data.get("ok"):
            params = data.get("parameters") or {}
            raise TelegramError(
                data.get("description", "Неизвестная ошибка Telegram"),
                error_code=data.get("error_code", resp.status_code),
                migrate_to_chat_id=params.get("migrate_to_chat_id"),
                retry_after=params.get("retry_after"),
            )
        return data["result"]

    async def get_me(self, token: str) -> dict[str, Any]:
        return await self._call(token, "getMe")

    async def get_chat(self, token: str, chat_id: int | str) -> ChatInfo:
        r = await self._call(token, "getChat", {"chat_id": chat_id})
        return ChatInfo(chat_id=r["id"], title=r.get("title") or str(r["id"]), type=r["type"])

    async def delete_webhook(self, token: str) -> None:
        # Вебхук и getUpdates взаимоисключающие — без этого polling получит 409.
        await self._call(token, "deleteWebhook", {"drop_pending_updates": False})

    async def get_updates(self, token: str, offset: int) -> list[dict[str, Any]]:
        return await self._call(
            token,
            "getUpdates",
            {
                "offset": offset,
                "timeout": LONG_POLL_SECONDS,
                "allowed_updates": ["message", "my_chat_member", "callback_query"],
            },
            timeout=LONG_POLL_SECONDS + 15,
        )

    async def send_message(
        self,
        token: str,
        chat_id: int,
        text: str,
        reply_to: int | None = None,
        parse_mode: str | None = None,
        buttons: list[list[dict[str, str]]] | None = None,
    ) -> int:
        payload: dict[str, Any] = {"chat_id": chat_id, "text": text}
        if reply_to:
            payload["reply_parameters"] = {"message_id": reply_to, "allow_sending_without_reply": True}
        if parse_mode:
            payload["parse_mode"] = parse_mode
            payload["link_preview_options"] = {"is_disabled": True}
        if buttons:
            payload["reply_markup"] = {"inline_keyboard": buttons}
        r = await self._call(token, "sendMessage", payload)
        return r["message_id"]

    async def edit_message_text(self, token: str, chat_id: int, message_id: int, text: str) -> None:
        """Заменить текст и убрать inline-кнопки (вопрос «выберите тип» → ответ)."""
        await self._call(
            token,
            "editMessageText",
            {"chat_id": chat_id, "message_id": message_id, "text": text, "reply_markup": {"inline_keyboard": []}},
        )

    async def answer_callback(self, token: str, callback_id: str, text: str | None = None) -> None:
        payload: dict[str, Any] = {"callback_query_id": callback_id}
        if text:
            payload["text"] = text
        await self._call(token, "answerCallbackQuery", payload)

    async def copy_message(
        self,
        token: str,
        chat_id: int,
        from_chat_id: int,
        message_id: int,
        reply_to: int | None = None,
        caption: str | None = None,
        parse_mode: str | None = None,
    ) -> int:
        """Копия любого сообщения (текст, кружок, файл, фото, видео, голос…)
        без пометки «Переслано от» — в группе оно выглядит как сообщение бота.
        ``caption`` заменяет подпись медиа (фото/видео/файл/голос)."""
        payload: dict[str, Any] = {"chat_id": chat_id, "from_chat_id": from_chat_id, "message_id": message_id}
        if reply_to:
            payload["reply_parameters"] = {"message_id": reply_to, "allow_sending_without_reply": True}
        if caption is not None:
            payload["caption"] = caption
        if parse_mode:
            payload["parse_mode"] = parse_mode
        r = await self._call(token, "copyMessage", payload)
        return r["message_id"]
