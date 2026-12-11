"""Клавиатуры бота (спека15 §2-§4): reply-меню + inline-выбор/подтверждение.

Кнопки с фиксированным текстом (не из каталога БД) — двуязычные: словарь
``{"ru": ..., "uz": ...}`` вместо строки. Рендер выбирает нужный язык по
``lang`` (см. ``main_menu_keyboard`` и т.д.), а хендлеры matching делают по
``F.text.in_(_variants(...))`` — обеим вариантам сразу, т.к. aiogram-фильтр
строится один раз при импорте, до того как известен язык конкретного юзера.

Строится из простых объектов с ``.id``/``.name`` (ORM-модели каталога и
``ProductMatch`` из ``modules/ai/schemas.py`` одинаково подходят) — модуль не
завязан на конкретный тип, чтобы не тащить сюда импорты моделей БД.
"""

from typing import Protocol

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from app.shared.enums import Language

BTN_REQUEST_PHONE = {"ru": "📱 Отправить номер телефона", "uz": "📱 Telefon raqamini yuborish"}
BTN_MENU_ISSUANCE = {"ru": "📦 Заявка на товар", "uz": "📦 Mahsulot so'rovi"}
BTN_MENU_EXPENSE = {"ru": "💵 Расход денег", "uz": "💵 Pul xarajati"}
BTN_MENU_SUPPORT = {"ru": "🛠 IT-проблема", "uz": "🛠 IT-muammo"}
# Ссылка на отдельный бот «Kampus service» (сервис notifier/). Название —
# имя собственное, одинаковое на обоих языках. Reply-кнопка сама URL открыть
# не может, поэтому по нажатию бот отвечает inline-кнопкой со ссылкой.
BTN_MENU_KAMPUS = {"ru": "Kampus service", "uz": "Kampus service"}
BTN_SHOW_ALL = {"ru": "📋 Показать весь список", "uz": "📋 Butun ro'yxatni ko'rsatish"}
BTN_CONFIRM = {"ru": "✅ Отправить", "uz": "✅ Yuborish"}
BTN_CANCEL = {"ru": "❌ Отмена", "uz": "❌ Bekor qilish"}
_BTN_BACK = {"ru": "« Назад", "uz": "« Orqaga"}
_BTN_NEXT = {"ru": "Вперёд »", "uz": "Oldinga »"}

CB_SHOW_ALL_PRODUCTS = "prodlist:1"


def variants(labels: dict[str, str]) -> frozenset[str]:
    """Обе языковые версии кнопки — для ``F.text.in_(...)`` в handlers.py:
    router собирается один раз при импорте, до того как известен язык
    конкретного пользователя, поэтому фильтр matching-ит любую из двух."""
    return frozenset(labels.values())


def _label(labels: dict[str, str], lang: Language) -> str:
    return labels.get(lang.value, labels["ru"])


class _NamedRow(Protocol):
    id: int
    name: str


def request_phone_keyboard(lang: Language | None = None) -> ReplyKeyboardMarkup:
    """§2 шаг 2: единственная reply-кнопка ``request_contact``.

    ``lang=None`` — до привязки язык ещё не известен (см. i18n.t_both):
    подпись кнопки показывает оба варианта сразу, а не жёстко русский."""
    label = (
        _label(BTN_REQUEST_PHONE, lang)
        if lang is not None
        else "📱 Отправить номер / Raqamni yuborish"
    )
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=label, request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def main_menu_keyboard(lang: Language, kampus_url: str | None = None) -> ReplyKeyboardMarkup:
    """Главное меню после привязки: «Заявка на товар» / «Расход денег» /
    «IT-проблема» (+ «Kampus service», если в «Интеграциях» задана ссылка на
    тот бот — её передаёт вызывающий хендлер, см. handlers._main_menu)."""
    keyboard = [
        [
            KeyboardButton(text=_label(BTN_MENU_ISSUANCE, lang)),
            KeyboardButton(text=_label(BTN_MENU_EXPENSE, lang)),
        ],
        [KeyboardButton(text=_label(BTN_MENU_SUPPORT, lang))],
    ]
    if kampus_url:
        keyboard[1].append(KeyboardButton(text=_label(BTN_MENU_KAMPUS, lang)))
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)


def kampus_service_keyboard(url: str) -> InlineKeyboardMarkup:
    """Inline-кнопка-ссылка на бот «Kampus service»."""
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=BTN_MENU_KAMPUS["ru"], url=url)]]
    )


def remove_keyboard() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()


def warehouses_keyboard(warehouses: list[_NamedRow]) -> InlineKeyboardMarkup:
    """§3 шаг 1: только склады ``allows_issuance=true`` (список уже
    отфильтрован вызывающим кодом — ``logic.list_issuance_warehouses``).
    Название склада — данные каталога, не текст интерфейса, не переводится."""
    rows = [[InlineKeyboardButton(text=w.name, callback_data=f"wh:{w.id}")] for w in warehouses]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def product_matches_keyboard(matches: list[_NamedRow], lang: Language) -> InlineKeyboardMarkup:
    """§3 шаг 3: до 5 кандидатов кнопками + «Показать весь список» (всегда
    доступна, даже если ``matches`` пуст — ручная альтернатива)."""
    rows = [[InlineKeyboardButton(text=m.name, callback_data=f"prod:{m.id}")] for m in matches]
    rows.append(
        [InlineKeyboardButton(text=_label(BTN_SHOW_ALL, lang), callback_data=CB_SHOW_ALL_PRODUCTS)]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def product_page_keyboard(
    items: list[_NamedRow], *, page: int, pages: int, lang: Language
) -> InlineKeyboardMarkup:
    """§3 шаг 3.3: постраничный список всей номенклатуры + Вперёд/Назад."""
    rows = [[InlineKeyboardButton(text=p.name, callback_data=f"prod:{p.id}")] for p in items]
    nav: list[InlineKeyboardButton] = []
    if page > 1:
        nav.append(InlineKeyboardButton(text=_label(_BTN_BACK, lang), callback_data=f"prodlist:{page - 1}"))
    if page < pages:
        nav.append(InlineKeyboardButton(text=_label(_BTN_NEXT, lang), callback_data=f"prodlist:{page + 1}"))
    if nav:
        rows.append(nav)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def expense_categories_keyboard(categories: list[_NamedRow]) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=c.name, callback_data=f"cat:{c.id}")] for c in categories]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm_cancel_keyboard(confirm_cb: str, cancel_cb: str, lang: Language) -> InlineKeyboardMarkup:
    """§3 шаг 6 / §4 шаг 5: «✅ Отправить» / «❌ Отмена» под резюме."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=_label(BTN_CONFIRM, lang), callback_data=confirm_cb),
                InlineKeyboardButton(text=_label(BTN_CANCEL, lang), callback_data=cancel_cb),
            ]
        ]
    )
