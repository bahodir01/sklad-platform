"""Нормализация телефона (спека15 §2) — общая для двух направлений:

  * ``UsersService`` (модуль users): админ вводит номер через «Пользователи»
    в произвольном человеческом формате (пробелы/скобки/дефисы/00-префикс).
  * ``app.bot.logic``: сверяет входящий ``contact.phone_number`` от Telegram
    (обычно без ведущего '+') с уже нормализованным ``users.phone``.

Один и тот же формат на входе и выходе — иначе ручной ввод админа и то, что
шлёт Telegram, разойдутся и привязка по телефону не сработает.
"""

import re

_PHONE_STRIP_RE = re.compile(r"[^\d+]")
# Тот же формат, что CHECK ck_users_phone_format в БД.
PHONE_FORMAT_RE = re.compile(r"^\+\d{9,15}$")


def normalize_phone(raw: str) -> str | None:
    """Сырой ввод (ручной набор ИЛИ Telegram contact) → ``^\\+\\d{9,15}$``.

    ``None``, если после очистки формат всё равно не подходит (пустая
    строка, буквы, слишком короткий/длинный номер) — вызывающий код решает,
    как это трактовать (не найден / ошибка валидации).
    """
    if not raw:
        return None
    cleaned = _PHONE_STRIP_RE.sub("", raw.strip())
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    elif not cleaned.startswith("+"):
        cleaned = "+" + cleaned
    return cleaned if PHONE_FORMAT_RE.match(cleaned) else None
