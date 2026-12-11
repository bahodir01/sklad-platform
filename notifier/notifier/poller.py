"""Автоматическая пересылка: всё, что пишут боту в личку, уходит в его группы.

На каждого бота — своя asyncio-задача с long-poll getUpdates. Боты
добавляются/удаляются на лету: после любого изменения списка вызывается
PollerManager.sync(), который запускает недостающие задачи и гасит лишние.

Что делает бот с апдейтом:
  * личное сообщение (текст, кружок, файл, фото, видео, голос, стикер…) от
    разрешённого пользователя → бот спрашивает тип проблемы (inline-кнопки
    из списка типов бота); после выбора всё обращение уходит в каждую группу
    бота: шапка «📩 Yangi murojaat / #Тип / 🔗 @username» вписана в первое
    сообщение (см. _send_first), остальные — ответом на него; отправителю —
    «обращение принято» (или «не удалось», если ни одна группа не получила).
    Список типов пуст → без вопроса и хэштега, сразу;
  * /start → приветствие;
  * бота добавили/удалили из группы, или в группе кто-то написал → группа
    попадает/исчезает из «найденных» (кнопка «Найти группы» в панели);
  * группа стала супергруппой → chat_id в списке рассылки обновляется сам.
Сообщения ИЗ групп никуда не пересылаются — только личка → группы.
"""

import asyncio
import contextlib
import html
import logging
import re
from dataclasses import dataclass, field
from typing import Any

from notifier.storage import Bot, Category, Group, NotFound, SeenChat, Storage
from notifier.telegram import TelegramClient, TelegramError

log = logging.getLogger("notifier.poller")

GROUP_TYPES = ("group", "supergroup", "channel")
# Типы сообщений, у которых в Telegram бывает подпись (caption): шапку можно
# вписать прямо в неё. У кружка (video_note) и стикера подписи нет.
CAPTION_TYPES = ("photo", "video", "document", "audio", "voice", "animation")
# Лимиты Telegram (символы после разбора HTML). Считаем по строке с тегами —
# это строже, т.е. безопасно.
TEXT_LIMIT = 4096
CAPTION_LIMIT = 1024

TXT_START = (
    "Assalomu alaykum! 👋\n"
    "\n"
    "Yangi kampusimizda barcha uchun qulay sharoit yaratish ustida ishlayapmiz. "
    "Agar binoda biror nosozlik yoki kamchilikni sezsangiz — chiroq yonmasa, suv oqsa, "
    "internet ishlamasa, eshik yoki jihoz buzilgan bo'lsa — shu yerga yozib qoldiring.\n"
    "\n"
    "Murojaatingiz tegishli xodimlarga darhol yetkaziladi.\n"
    "\n"
    "📍 Iltimos, joyini aniq ko'rsating: bino, qavat, xona raqami.\n"
    "\n"
    "E'tiboringiz uchun rahmat! Birgalikda kampusimizni yanada qulay qilamiz. 🤝"
)
TXT_FORBIDDEN = "Sizga bu bot orqali xabar yuborishga ruxsat berilmagan. Administratorga ID raqamingizni yuboring: {uid}"
TXT_NO_GROUPS = "Bot hali hech qanday guruhga ulanmagan. Administratorga murojaat qiling."
TXT_SENT = "✅ Murojaatingiz qabul qilindi va mas'ul xodimlarga yuborildi. Rahmat!"
TXT_FAILED = "❌ Xabarni yuborib bo'lmadi. Iltimos, birozdan so'ng qayta urinib ko'ring."
TXT_CHOOSE = "Muammo turini tanlang 👇"
TXT_CHOSEN = "✅ Muammo turi: {name}"
TXT_EXPIRED = "Bu so'rov eskirgan. Xabaringizni qaytadan yuboring."
TXT_CATEGORY_GONE = "Bu tur o'chirilgan, boshqasini tanlang."

CB_PREFIX = "cat:"
# Сколько сообщений одного обращения держим до выбора типа (защита памяти).
MAX_PENDING_MESSAGES = 20


@dataclass
class BotStatus:
    state: str = "starting"  # starting | running | error
    last_error: str | None = None


@dataclass
class _Pending:
    """Обращение, для которого ждём выбора типа: все сообщения человека с
    момента первого (текст, фото, альбом…) уйдут в группу одним обращением."""

    messages: list[dict[str, Any]] = field(default_factory=list)
    prompt_id: int | None = None


class Relay:
    """Обработка одного апдейта. Отдельно от цикла — чтобы тестировать без сети."""

    def __init__(self, storage: Storage, tg: TelegramClient) -> None:
        self.storage = storage
        self.tg = tg
        # (bot_id, chat_id) → (media_group_id последнего отправленного альбома,
        # {group_id: id «якоря» в группе}). Поздние элементы альбома (пришли
        # уже после отправки) уходят ответом на якорь, а не новым обращением.
        self._albums: dict[tuple[str, int], tuple[str, dict[str, int]]] = {}
        # (bot_id, chat_id) → обращение, ждущее выбора типа. В памяти: после
        # рестарта неотправленный черновик теряется, человек просто пишет снова.
        self._pending: dict[tuple[str, int], _Pending] = {}

    async def handle(self, bot: Bot, update: dict[str, Any]) -> None:
        if "my_chat_member" in update:
            await self._on_membership(bot, update["my_chat_member"])
            return
        if "callback_query" in update:
            await self._on_callback(bot, update["callback_query"])
            return
        msg = update.get("message")
        if not msg:
            return
        chat = msg.get("chat") or {}
        if chat.get("type") in GROUP_TYPES:
            await self._on_group_message(bot, msg)
        elif chat.get("type") == "private":
            await self._on_private_message(bot, msg)

    async def _on_membership(self, bot: Bot, upd: dict[str, Any]) -> None:
        chat = upd.get("chat") or {}
        if chat.get("type") not in GROUP_TYPES:
            return
        status = (upd.get("new_chat_member") or {}).get("status")
        if status in ("member", "administrator"):
            await self.storage.record_seen_chat(bot.id, _seen(chat))
        elif status in ("left", "kicked"):
            await self.storage.forget_seen_chat(bot.id, chat["id"])

    async def _on_group_message(self, bot: Bot, msg: dict[str, Any]) -> None:
        chat = msg["chat"]
        new_id = msg.get("migrate_to_chat_id")
        if new_id:
            for g in self.storage.list_groups(bot.id):
                if g.chat_id == chat["id"]:
                    await self.storage.update_chat_id(g.id, new_id)
            await self.storage.forget_seen_chat(bot.id, chat["id"])
            await self.storage.record_seen_chat(
                bot.id, SeenChat(chat_id=new_id, title=chat.get("title") or str(new_id), type="supergroup")
            )
            return
        if msg.get("left_chat_member", {}).get("username") == bot.username:
            await self.storage.forget_seen_chat(bot.id, chat["id"])
            return
        await self.storage.record_seen_chat(bot.id, _seen(chat))

    # ── личка: обращение ────────────────────────────────────────────

    async def _on_private_message(self, bot: Bot, msg: dict[str, Any]) -> None:
        chat_id = msg["chat"]["id"]
        user_id = (msg.get("from") or {}).get("id")
        key = (bot.id, chat_id)

        if (msg.get("text") or "").startswith("/start"):
            self._pending.pop(key, None)
            await self._reply(bot, chat_id, TXT_START)
            return
        if bot.allowed_user_ids and user_id not in bot.allowed_user_ids:
            await self._reply(bot, chat_id, TXT_FORBIDDEN.format(uid=user_id), msg["message_id"])
            return
        if not self.storage.list_groups(bot.id):
            await self._reply(bot, chat_id, TXT_NO_GROUPS, msg["message_id"])
            return

        # Поздний элемент уже отправленного альбома — ответом на его якорь.
        album = msg.get("media_group_id")
        sent_album = self._albums.get(key)
        if album and sent_album and sent_album[0] == album and key not in self._pending:
            await self._append_to_album(bot, chat_id, msg, sent_album[1])
            return

        if not bot.categories:
            # Типы не настроены — отправляем сразу, без вопроса и хэштега.
            await self._send_report(bot, chat_id, [msg], category=None)
            return

        pending = self._pending.get(key)
        if pending is None:
            pending = self._pending[key] = _Pending()
        if len(pending.messages) < MAX_PENDING_MESSAGES:
            pending.messages.append(msg)
        if pending.prompt_id is None:
            # Спрашиваем один раз на обращение (альбом из 5 фото — один вопрос).
            pending.prompt_id = 0  # «вопрос уже задаётся»: не задать дважды
            try:
                pending.prompt_id = await self.tg.send_message(
                    bot.token, chat_id, TXT_CHOOSE, reply_to=msg["message_id"],
                    buttons=_category_buttons(bot.categories),
                )
            except TelegramError as exc:
                pending.prompt_id = None
                log.warning("bot %s: category prompt failed: %s", bot.username, exc.description)

    async def _on_callback(self, bot: Bot, cq: dict[str, Any]) -> None:
        data = cq.get("data") or ""
        message = cq.get("message") or {}
        chat_id = (message.get("chat") or {}).get("id")
        if not data.startswith(CB_PREFIX) or chat_id is None:
            await self._answer(bot, cq["id"])
            return
        key = (bot.id, chat_id)
        pending = self._pending.get(key)
        if pending is None or pending.prompt_id != message.get("message_id"):
            await self._answer(bot, cq["id"], TXT_EXPIRED)
            return
        category = next((c for c in bot.categories if c.id == data[len(CB_PREFIX):]), None)
        if category is None:
            # Тип удалили, пока человек выбирал — показываем актуальный список.
            await self._answer(bot, cq["id"], TXT_CATEGORY_GONE)
            if bot.categories:
                pending.prompt_id = await self.tg.send_message(
                    bot.token, chat_id, TXT_CHOOSE, buttons=_category_buttons(bot.categories)
                )
            else:
                self._pending.pop(key, None)
                await self._send_report(bot, chat_id, pending.messages, category=None)
            return

        self._pending.pop(key, None)
        await self._answer(bot, cq["id"])
        with contextlib.suppress(TelegramError):
            await self.tg.edit_message_text(
                bot.token, chat_id, message["message_id"], TXT_CHOSEN.format(name=category.name)
            )
        await self._send_report(bot, chat_id, pending.messages, category=category.name)

    # ── доставка ────────────────────────────────────────────────────

    async def _send_report(
        self, bot: Bot, chat_id: int, messages: list[dict[str, Any]], category: str | None
    ) -> None:
        """Обращение (1+ сообщений человека) → в каждую группу бота. Шапка
        вписывается в первое сообщение, остальные — ответом на него."""
        groups = self.storage.list_groups(bot.id)
        if not groups or not messages:
            return
        header = sender_header(messages[0].get("from") or {}, category)
        anchors: dict[str, int] = {}

        async def deliver(group_id: str, target: int) -> None:
            anchor = await self._send_first(bot, target, chat_id, messages[0], header)
            anchors[group_id] = anchor
            for m in messages[1:]:
                await self.tg.copy_message(bot.token, target, chat_id, m["message_id"], reply_to=anchor)

        errors = await self._to_all_groups(bot, groups, deliver)

        # Альбом мог быть не последним (фото, потом текст) — берём последний
        # из встреченных: его запоздавшие элементы должны прицепиться сюда же.
        last_album = next((m["media_group_id"] for m in reversed(messages) if m.get("media_group_id")), None)
        if last_album:
            self._albums[(bot.id, chat_id)] = (last_album, anchors)
        # Отправителю — без технических подробностей: если хотя бы одна группа
        # получила, обращение дошло до ответственных. Ошибки по группам — в логе.
        delivered = len(errors) < len(groups)
        await self._reply(bot, chat_id, TXT_SENT if delivered else TXT_FAILED, messages[0]["message_id"])

    async def _append_to_album(
        self, bot: Bot, chat_id: int, msg: dict[str, Any], anchors: dict[str, int]
    ) -> None:
        groups = [g for g in self.storage.list_groups(bot.id) if g.id in anchors]

        async def deliver(group_id: str, target: int) -> None:
            await self.tg.copy_message(bot.token, target, chat_id, msg["message_id"], reply_to=anchors[group_id])

        await self._to_all_groups(bot, groups, deliver)

    async def _to_all_groups(self, bot: Bot, groups: list[Group], deliver) -> list[str]:  # noqa: ANN001
        async def one(g: Group) -> str | None:
            try:
                try:
                    await deliver(g.id, g.chat_id)
                except TelegramError as exc:
                    if not exc.migrate_to_chat_id:
                        raise
                    # Группа стала супергруппой: запоминаем новый id и повторяем.
                    await self.storage.update_chat_id(g.id, exc.migrate_to_chat_id)
                    await deliver(g.id, exc.migrate_to_chat_id)
                return None
            except TelegramError as exc:
                log.warning("bot %s → group %s: %s", bot.username, g.title, exc.description)
                return f"{g.title}: {exc.description}"

        return [e for e in await asyncio.gather(*(one(g) for g in groups)) if e]

    async def _send_first(
        self, bot: Bot, target: int, from_chat: int, msg: dict[str, Any], header: str
    ) -> int:
        """Первое сообщение обращения вместе с шапкой — по возможности ОДНИМ
        сообщением. Возвращает id «якоря» (на него отвечают остальные).

        * текст → sendMessage(шапка + текст);
        * фото/видео/файл/голос/аудио/GIF → copyMessage с подписью
          «шапка + исходная подпись»;
        * кружок, стикер и пр. подписи не имеют (ограничение Telegram), или
          текст слишком длинный — шапка отдельно, содержимое ответом на неё.
        """
        text = msg.get("text")
        if text is not None:
            combined = f"{header}\n\n{html.escape(text, quote=False)}"
            if len(combined) <= TEXT_LIMIT:
                return await self.tg.send_message(bot.token, target, combined, parse_mode="HTML")
        elif any(k in msg for k in CAPTION_TYPES):
            caption = msg.get("caption")
            combined = f"{header}\n\n{html.escape(caption, quote=False)}" if caption else header
            if len(combined) <= CAPTION_LIMIT:
                return await self.tg.copy_message(
                    bot.token, target, from_chat, msg["message_id"], caption=combined, parse_mode="HTML"
                )
        header_id = await self.tg.send_message(bot.token, target, header, parse_mode="HTML")
        await self.tg.copy_message(bot.token, target, from_chat, msg["message_id"], reply_to=header_id)
        return header_id

    async def _reply(self, bot: Bot, chat_id: int, text: str, reply_to: int | None = None) -> None:
        try:
            await self.tg.send_message(bot.token, chat_id, text, reply_to=reply_to)
        except TelegramError as exc:
            log.warning("bot %s: reply failed: %s", bot.username, exc.description)

    async def _answer(self, bot: Bot, callback_id: str, text: str | None = None) -> None:
        with contextlib.suppress(TelegramError):
            await self.tg.answer_callback(bot.token, callback_id, text)


def _category_buttons(categories: list[Category]) -> list[list[dict[str, str]]]:
    buttons = [{"text": c.name, "callback_data": f"{CB_PREFIX}{c.id}"} for c in categories]
    return [buttons[i : i + 2] for i in range(0, len(buttons), 2)]  # по 2 в ряд


def hashtag(name: str) -> str:
    """«Suv ta'minoti» → «#Suv_taminoti». Хэштег Telegram — буквы, цифры, «_»:
    апострофы (o', g') выкидываем, прочие разделители → «_»."""
    for ch in "'‘’ʻʼ`":
        name = name.replace(ch, "")
    tag = re.sub(r"\W+", "_", name).strip("_")
    return f"#{tag}" if tag else ""


def sender_header(user: dict[str, Any], category: str | None = None) -> str:
    """Шапка обращения в группе: тип проблемы хэштегом + @username (имя не
    показываем по решению заказчика). Экранируется для parse_mode=HTML."""
    username = user.get("username")
    handle = f"@{html.escape(username, quote=False)}" if username else "username yo'q"
    lines = ["📩 <b>Yangi murojaat</b>"]
    tag = hashtag(category) if category else ""
    if tag:
        lines.append(html.escape(tag, quote=False))
    lines.append(f"🔗 {handle}")
    return "\n".join(lines)


def _seen(chat: dict[str, Any]) -> SeenChat:
    return SeenChat(chat_id=chat["id"], title=chat.get("title") or str(chat["id"]), type=chat.get("type", "group"))


class PollerManager:
    def __init__(self, storage: Storage, tg: TelegramClient, *, idle_backoff: float = 5.0) -> None:
        self.storage = storage
        self.tg = tg
        self.relay = Relay(storage, tg)
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._status: dict[str, BotStatus] = {}
        self._backoff = idle_backoff

    def status(self, bot_id: str) -> BotStatus:
        return self._status.get(bot_id, BotStatus(state="stopped"))

    def sync(self) -> None:
        current = {b.id for b in self.storage.list_bots()}
        for bot_id in list(self._tasks):
            if bot_id not in current:
                self._tasks.pop(bot_id).cancel()
                self._status.pop(bot_id, None)
        for bot_id in current - set(self._tasks):
            self._status[bot_id] = BotStatus()
            self._tasks[bot_id] = asyncio.create_task(self._run(bot_id), name=f"poller-{bot_id}")

    async def stop_all(self) -> None:
        tasks = list(self._tasks.values())
        self._tasks.clear()
        for t in tasks:
            t.cancel()
        for t in tasks:
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await t

    async def _run(self, bot_id: str) -> None:
        status = self._status[bot_id]
        webhook_cleared = False
        delay = self._backoff
        while True:
            try:
                bot = self.storage.get_bot(bot_id)
            except NotFound:
                return
            try:
                if not webhook_cleared:
                    await self.tg.delete_webhook(bot.token)
                    webhook_cleared = True
                updates = await self.tg.get_updates(bot.token, bot.offset)
                status.state, status.last_error = "running", None
                delay = self._backoff
            except TelegramError as exc:
                status.state, status.last_error = "error", exc.description
                log.warning("bot %s: getUpdates failed: %s", bot.username, exc.description)
                wait = exc.retry_after or delay
                delay = min(delay * 2, 300)
                await asyncio.sleep(wait)
                continue

            for upd in updates:
                try:
                    await self.relay.handle(bot, upd)
                except Exception:  # noqa: BLE001 — один кривой апдейт не должен ронять бота
                    log.exception("bot %s: update %s failed", bot.username, upd.get("update_id"))
                # Подтверждаем ПОСЛЕ обработки: при падении процесса апдейт
                # придёт снова (лучше редкий дубль, чем потерянное сообщение).
                await self.storage.set_offset(bot_id, upd["update_id"] + 1)
            # Отдаём управление циклу событий: если getUpdates вернулся мгновенно
            # (прокси/тест без long-poll), остальные боты и API не голодают.
            await asyncio.sleep(0)
