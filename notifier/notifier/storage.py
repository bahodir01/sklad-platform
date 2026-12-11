"""JSON-хранилище ботов и групп.

Почему файл, а не БД: требование — сервис не должен зависеть от базы
платформы. Объём данных крошечный (десятки записей), один процесс —
asyncio.Lock + атомарная запись (tmp + os.replace) достаточно.
"""

import asyncio
import json
import os
import uuid
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any


@dataclass
class Category:
    """Тип проблемы (Elektr, Suv toshqini…). В группу уходит хэштегом #Имя."""

    id: str
    name: str


# Стартовый набор для нового бота (кампус). Дальше админ правит список сам.
DEFAULT_CATEGORIES: tuple[str, ...] = (
    "Elektr",
    "Suv ta'minoti",
    "Suv toshqini",
    "Kanalizatsiya",
    "Isitish",
    "Konditsioner",
    "Internet",
    "Kompyuter va texnika",
    "Eshik va deraza",
    "Mebel",
    "Lift",
    "Tozalik",
    "Xavfsizlik",
    "Boshqa",
)


def _new_id() -> str:
    return uuid.uuid4().hex


def default_categories() -> list[Category]:
    return [Category(id=_new_id(), name=n) for n in DEFAULT_CATEGORIES]


@dataclass
class SeenChat:
    """Группа, где бот состоит (узнали из апдейтов) — кандидат на добавление."""

    chat_id: int
    title: str
    type: str


@dataclass
class Bot:
    id: str
    name: str
    token: str
    username: str
    # Кто может писать боту для пересылки в группы. Пусто — любой.
    allowed_user_ids: list[int] = field(default_factory=list)
    # offset getUpdates: переживает рестарт, иначе Telegram повторно отдаст
    # неподтверждённые апдейты и сообщения задублируются в группах.
    offset: int = 0
    seen_chats: list[SeenChat] = field(default_factory=list)
    # Типы проблем. Пусто — бот не спрашивает тип, пересылает сразу.
    categories: list[Category] = field(default_factory=default_categories)


@dataclass
class Group:
    id: str
    title: str
    chat_id: int
    bot_id: str


@dataclass
class State:
    bots: list[Bot] = field(default_factory=list)
    groups: list[Group] = field(default_factory=list)


class NotFound(Exception):
    pass


class Conflict(Exception):
    pass


def _known(cls: type, raw: dict[str, Any]) -> dict[str, Any]:
    names = {f.name for f in fields(cls)}
    return {k: v for k, v in raw.items() if k in names}


class Storage:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = asyncio.Lock()
        self._needs_flush = False
        self._state = self._load()
        if self._needs_flush:
            # Стартовые типы выданы ботам из старого файла — фиксируем их id,
            # иначе после рестарта кнопки в уже отправленных вопросах «умрут».
            self._flush()

    # ── чтение/запись файла ─────────────────────────────────────────
    def _load(self) -> State:
        if not self._path.exists():
            return State()
        raw = json.loads(self._path.read_text(encoding="utf-8") or "{}")
        bots = []
        for b in raw.get("bots", []):
            bot = Bot(**_known(Bot, b))
            bot.seen_chats = [SeenChat(**c) for c in b.get("seen_chats", [])]
            # Ключа нет — файл старше этой функции: даём стартовый набор.
            # Пустой список — админ сознательно убрал все типы, не трогаем.
            if "categories" in b:
                bot.categories = [Category(**c) for c in b["categories"]]
            else:
                self._needs_flush = True
            bots.append(bot)
        return State(bots=bots, groups=[Group(**_known(Group, g)) for g in raw.get("groups", [])])

    def _flush(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        tmp.write_text(
            json.dumps(asdict(self._state), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(tmp, self._path)  # атомарно: при падении файл не битый

    # ── боты ────────────────────────────────────────────────────────
    def list_bots(self) -> list[Bot]:
        return list(self._state.bots)

    def get_bot(self, bot_id: str) -> Bot:
        for b in self._state.bots:
            if b.id == bot_id:
                return b
        raise NotFound(f"Бот {bot_id} не найден")

    async def add_bot(
        self, name: str, token: str, username: str, allowed_user_ids: list[int] | None = None
    ) -> Bot:
        async with self._lock:
            if any(b.token == token for b in self._state.bots):
                raise Conflict("Этот бот уже добавлен")
            bot = Bot(
                id=uuid.uuid4().hex,
                name=name,
                token=token,
                username=username,
                allowed_user_ids=list(allowed_user_ids or []),
            )
            self._state.bots.append(bot)
            self._flush()
            return bot

    async def update_bot(
        self, bot_id: str, *, name: str | None = None, allowed_user_ids: list[int] | None = None
    ) -> Bot:
        async with self._lock:
            bot = self.get_bot(bot_id)
            if name is not None:
                bot.name = name
            if allowed_user_ids is not None:
                bot.allowed_user_ids = list(dict.fromkeys(allowed_user_ids))
            self._flush()
            return bot

    async def add_category(self, bot_id: str, name: str) -> Category:
        async with self._lock:
            bot = self.get_bot(bot_id)
            name = " ".join(name.split())
            if any(c.name.casefold() == name.casefold() for c in bot.categories):
                raise Conflict(f"«{name}» turi allaqachon bor")
            cat = Category(id=_new_id(), name=name)
            bot.categories.append(cat)
            self._flush()
            return cat

    async def delete_category(self, bot_id: str, category_id: str) -> None:
        async with self._lock:
            bot = self.get_bot(bot_id)
            if not any(c.id == category_id for c in bot.categories):
                raise NotFound(f"Тип {category_id} не найден")
            bot.categories = [c for c in bot.categories if c.id != category_id]
            self._flush()

    async def delete_bot(self, bot_id: str) -> None:
        async with self._lock:
            self.get_bot(bot_id)
            self._state.bots = [b for b in self._state.bots if b.id != bot_id]
            # Группы без бота бесполезны — удаляем каскадом.
            self._state.groups = [g for g in self._state.groups if g.bot_id != bot_id]
            self._flush()

    async def set_offset(self, bot_id: str, offset: int) -> None:
        async with self._lock:
            try:
                self.get_bot(bot_id).offset = offset
            except NotFound:
                return  # бота удалили, пока шёл long-poll
            self._flush()

    async def record_seen_chat(self, bot_id: str, chat: SeenChat) -> None:
        async with self._lock:
            try:
                bot = self.get_bot(bot_id)
            except NotFound:
                return
            bot.seen_chats = [c for c in bot.seen_chats if c.chat_id != chat.chat_id] + [chat]
            self._flush()

    async def forget_seen_chat(self, bot_id: str, chat_id: int) -> None:
        async with self._lock:
            try:
                bot = self.get_bot(bot_id)
            except NotFound:
                return
            bot.seen_chats = [c for c in bot.seen_chats if c.chat_id != chat_id]
            self._flush()

    # ── группы ──────────────────────────────────────────────────────
    def list_groups(self, bot_id: str | None = None) -> list[Group]:
        return [g for g in self._state.groups if bot_id is None or g.bot_id == bot_id]

    def get_group(self, group_id: str) -> Group:
        for g in self._state.groups:
            if g.id == group_id:
                return g
        raise NotFound(f"Группа {group_id} не найдена")

    async def add_group(self, title: str, chat_id: int, bot_id: str) -> Group:
        async with self._lock:
            self.get_bot(bot_id)
            if any(g.chat_id == chat_id and g.bot_id == bot_id for g in self._state.groups):
                raise Conflict("Эта группа уже добавлена для этого бота")
            group = Group(id=uuid.uuid4().hex, title=title, chat_id=chat_id, bot_id=bot_id)
            self._state.groups.append(group)
            self._flush()
            return group

    async def delete_group(self, group_id: str) -> None:
        async with self._lock:
            self.get_group(group_id)
            self._state.groups = [g for g in self._state.groups if g.id != group_id]
            self._flush()

    async def update_chat_id(self, group_id: str, new_chat_id: int) -> None:
        """Группа превратилась в супергруппу — Telegram выдал новый chat_id."""
        async with self._lock:
            try:
                self.get_group(group_id).chat_id = new_chat_id
            except NotFound:
                return
            self._flush()
