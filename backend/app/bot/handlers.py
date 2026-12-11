"""Диалоги Telegram-бота (спека15 §2-§4): aiogram Router, подключается в
main.py. Хендлеры — тонкие: разбор апдейта → вызов ``app.bot.logic``/
``app.modules.ai.service`` → отрисовка ответа клавиатурой из
``app.bot.keyboards``. Бизнес-правила живут в вызываемых сервисах
(``IssuanceService``/``CashService``/``resolve_product_query``), не здесь.

Каждый хендлер, которому нужна БД, открывает СВОЮ сессию через
``SessionLocal()`` и закрывает её по выходу из ``async with`` — тот же
принцип «один вызов = одна транзакция» (архитектура §2), что и HTTP-слой:
Telegram-апдейт для бота — то же самое, что HTTP-запрос для FastAPI.

Двуязычность (вне спека15, ru|uz-лотин): каждый текст идёт через
``app.bot.i18n.t(key, user.language, ...)``. До привязки аккаунта язык ещё
не известен — такие сообщения идут через ``i18n.t_both`` (оба языка сразу,
см. i18n.py). Кнопки с фиксированным текстом матчатся по ОБОИМ вариантам
сразу (``kb.variants(...)``) — router строится один раз при импорте,
раньше, чем известен язык конкретного собеседника.
"""

from __future__ import annotations

import logging
from decimal import Decimal

from aiogram import Bot, F, Router
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardMarkup

from app.bot import i18n
from app.bot import keyboards as kb
from app.bot import logic
from app.bot.states import ExpenseStates, IssuanceStates, SupportStates
from app.core.database import SessionLocal
from app.core.exceptions import DomainError
from app.modules.admin.service import IntegrationService
from app.modules.ai.service import find_all_paginated, resolve_product_query
from app.modules.auth.models import User
from app.shared.enums import Language, UserRole

logger = logging.getLogger(__name__)
router = Router(name="sklad_bot")

_PRODUCT_PAGE_SIZE = 8


# ══════════════════════ /start и привязка (спека15 §2) ════════════════


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    if message.chat.type != "private":
        # /start в группе (напр. служебной группе IT-поддержки) — это меню
        # личного диалога, здесь ему нет смысла: молча игнорируем, не пишем
        # в группу (request_phone_keyboard ниже физически нельзя отправить
        # не в приватный чат — Telegram отклонит запросом contact-кнопки).
        return
    await state.clear()
    async with SessionLocal() as session:
        user = await logic.find_user_by_chat_id(session, message.chat.id)
    if user is None:
        await message.answer(
            i18n.t_both("start_need_phone"),
            reply_markup=kb.request_phone_keyboard(),
        )
        return
    await _greet_or_reject(message, user)


async def _greet_or_reject(message: Message, user: User) -> None:
    """Общий текст приветствия/отказа — используется и повторным /start, и
    сразу после успешной привязки (спека15 §2, шаги 3 и 5)."""
    lang = user.language
    if not user.is_active:
        await message.answer(i18n.t("inactive", lang), reply_markup=kb.remove_keyboard())
        return
    if user.role == UserRole.admin:
        await message.answer(i18n.t("admin_only", lang), reply_markup=kb.remove_keyboard())
        return
    await message.answer(
        i18n.t(
            "greet_ok", lang, name=user.full_name, role=i18n.role_label(user.role.value, lang)
        ),
        reply_markup=await _main_menu(lang),
    )


@router.message(F.contact)
async def on_contact(message: Message, state: FSMContext) -> None:
    await state.clear()
    contact = message.contact
    if contact.user_id is not None and message.from_user is not None and contact.user_id != message.from_user.id:
        # Пересланный чужой контакт — не подтверждение личности отправителя.
        await message.answer(
            i18n.t_both("send_own_phone"),
            reply_markup=kb.request_phone_keyboard(),
        )
        return

    async with SessionLocal() as session:
        outcome = await logic.bind_telegram_account(
            session, phone_raw=contact.phone_number, chat_id=message.chat.id
        )

    if outcome.status == "not_found":
        await message.answer(
            i18n.t_both("phone_not_found"), reply_markup=kb.request_phone_keyboard()
        )
        return
    if outcome.status == "chat_taken":
        await message.answer(i18n.t_both("chat_taken"), reply_markup=kb.remove_keyboard())
        return
    await _greet_or_reject(message, outcome.user)  # type: ignore[arg-type]


async def _require_employee(message: Message) -> User | None:
    """Общий guard перед любым действием в меню: привязан, активен, не
    admin. Сам отвечает отказом и возвращает ``None``, если что-то не так —
    вызывающий хендлер просто делает ``return``."""
    if message.chat.type != "private":
        # Групповой чат (напр. служебная группа IT-поддержки) сюда попадает
        # только через fallback — это не адресованное боту сообщение, меню
        # тут не при чём. Молча ничего не делаем (см. cmd_start — та же
        # причина: request_phone_keyboard нельзя отправить не в приватный чат).
        return None
    async with SessionLocal() as session:
        user = await logic.find_user_by_chat_id(session, message.chat.id)
    if user is None:
        await message.answer(i18n.t_both("bind_first"), reply_markup=kb.request_phone_keyboard())
        return None
    if not user.is_active:
        await message.answer(i18n.t("inactive", user.language), reply_markup=kb.remove_keyboard())
        return None
    if user.role == UserRole.admin:
        await message.answer(i18n.t("admin_only", user.language), reply_markup=kb.remove_keyboard())
        return None
    return user


# ══════════════════════ Главное меню ═══════════════════════════════════


@router.message(F.text.in_(kb.variants(kb.BTN_MENU_ISSUANCE)))
async def menu_issuance(message: Message, state: FSMContext) -> None:
    await state.clear()
    user = await _require_employee(message)
    if user is None:
        return
    lang = user.language
    async with SessionLocal() as session:
        warehouses = await logic.list_issuance_warehouses(session)
    if not warehouses:
        await message.answer(i18n.t("no_issuance_warehouses", lang))
        return
    await state.set_state(IssuanceStates.choosing_warehouse)
    await message.answer(i18n.t("choose_warehouse", lang), reply_markup=kb.warehouses_keyboard(warehouses))


@router.message(F.text.in_(kb.variants(kb.BTN_MENU_EXPENSE)))
async def menu_expense(message: Message, state: FSMContext) -> None:
    await state.clear()
    user = await _require_employee(message)
    if user is None:
        return
    lang = user.language
    if not user.can_submit_expenses:
        # Точечный запрет (вне спека15) — проверяем СРАЗУ, а не в конце
        # диалога: тот же отказ всё равно даст CashService.create_expense
        # (см. modules/cash/service.py), но зачем гонять человека через
        # категорию/сумму/описание/фото, если результат заранее известен.
        await message.answer(i18n.t("expense_forbidden", lang))
        return
    async with SessionLocal() as session:
        categories = await logic.list_active_expense_categories(session)
    if not categories:
        await message.answer(i18n.t("no_expense_categories", lang))
        return
    await state.set_state(ExpenseStates.choosing_category)
    await message.answer(
        i18n.t("choose_expense_category", lang),
        reply_markup=kb.expense_categories_keyboard(categories),
    )


@router.message(F.text.in_(kb.variants(kb.BTN_MENU_SUPPORT)))
async def menu_support(message: Message, state: FSMContext) -> None:
    await state.clear()
    user = await _require_employee(message)
    if user is None:
        return
    lang = user.language
    async with SessionLocal() as session:
        group_chat_id = await IntegrationService(session).get_support_group_chat_id()
    if group_chat_id is None:
        await message.answer(i18n.t("support_not_configured", lang))
        return
    await state.set_state(SupportStates.entering_message)
    await message.answer(i18n.t("describe_problem", lang))


@router.message(F.text.in_(kb.variants(kb.BTN_MENU_KAMPUS)))
async def menu_kampus_service(message: Message, state: FSMContext) -> None:
    """«Kampus service» — только ссылка на отдельный бот (notifier/), никаких
    данных туда не передаём. Начатый диалог сбрасываем, как и другие пункты
    меню, — человек ушёл из него сам."""
    await state.clear()
    user = await _require_employee(message)
    if user is None:
        return
    url = await _kampus_service_link()
    if url is None:
        # Ссылку убрали в «Интеграциях», а у человека осталось старое меню.
        await message.answer(
            i18n.t("fallback_choose_action", user.language),
            reply_markup=kb.main_menu_keyboard(user.language),
        )
        return
    await message.answer(
        i18n.t("kampus_service", user.language),
        reply_markup=kb.kampus_service_keyboard(url),
    )


# ══════════════════════ Заявка на товар (спека15 §3) ═══════════════════


@router.callback_query(IssuanceStates.choosing_warehouse, F.data.startswith("wh:"))
async def issuance_pick_warehouse(callback: CallbackQuery, state: FSMContext) -> None:
    lang = await _lang_of(callback.message.chat.id)
    warehouse_id = int(callback.data.split(":", 1)[1])
    async with SessionLocal() as session:
        warehouse = await logic.get_warehouse(session, warehouse_id)
    if warehouse is None:
        await callback.answer(i18n.t("warehouse_not_found", lang), show_alert=True)
        return
    await state.update_data(warehouse_id=warehouse.id, warehouse_name=warehouse.name)
    await state.set_state(IssuanceStates.entering_product_query)
    await callback.message.edit_text(
        i18n.t("warehouse_picked_write_product", lang, warehouse=warehouse.name)
    )
    await callback.answer()


@router.message(IssuanceStates.entering_product_query, F.text)
async def issuance_search_product(message: Message, state: FSMContext) -> None:
    lang = await _lang_of(message.chat.id)
    query = message.text.strip()
    if not query:
        await message.answer(i18n.t("write_product_name", lang))
        return
    data = await state.get_data()
    async with SessionLocal() as session:
        result = await resolve_product_query(session, query, data["warehouse_id"])
    await state.set_state(IssuanceStates.choosing_product)
    if not result.matches:
        await message.answer(
            i18n.t("nothing_found", lang),
            reply_markup=kb.product_matches_keyboard([], lang),
        )
        return
    hint = i18n.t("hint_ai" if result.source == "ai" else "hint_similar", lang)
    await message.answer(hint, reply_markup=kb.product_matches_keyboard(result.matches, lang))


@router.callback_query(IssuanceStates.choosing_product, F.data.startswith("prodlist:"))
async def issuance_show_all_products(callback: CallbackQuery, state: FSMContext) -> None:
    lang = await _lang_of(callback.message.chat.id)
    page = int(callback.data.split(":", 1)[1])
    data = await state.get_data()
    async with SessionLocal() as session:
        result = await find_all_paginated(
            session, data["warehouse_id"], page, size=_PRODUCT_PAGE_SIZE
        )
    if not result.items:
        await callback.answer(i18n.t("product_list_empty", lang), show_alert=True)
        return
    await callback.message.edit_text(
        i18n.t("all_products_page", lang, page=result.page, pages=result.pages),
        reply_markup=kb.product_page_keyboard(result.items, page=result.page, pages=result.pages, lang=lang),
    )
    await callback.answer()


@router.callback_query(IssuanceStates.choosing_product, F.data.startswith("prod:"))
async def issuance_pick_product(callback: CallbackQuery, state: FSMContext) -> None:
    lang = await _lang_of(callback.message.chat.id)
    product_id = int(callback.data.split(":", 1)[1])
    async with SessionLocal() as session:
        product = await logic.get_product(session, product_id)
    if product is None:
        await callback.answer(i18n.t("product_not_found", lang), show_alert=True)
        return
    await state.update_data(product_id=product.id, product_name=product.name)
    await state.set_state(IssuanceStates.entering_qty)
    await callback.message.edit_text(i18n.t("product_picked_ask_qty", lang, product=product.name))
    await callback.answer()


@router.message(IssuanceStates.entering_qty, F.text)
async def issuance_enter_qty(message: Message, state: FSMContext) -> None:
    lang = await _lang_of(message.chat.id)
    qty = logic.parse_positive_decimal(message.text)
    if qty is None:
        await message.answer(i18n.t("qty_invalid", lang))
        return
    await state.update_data(qty=str(qty))
    await state.set_state(IssuanceStates.entering_reason)
    await message.answer(i18n.t("reason_prompt", lang))


@router.message(IssuanceStates.entering_reason, F.text)
async def issuance_enter_reason(message: Message, state: FSMContext) -> None:
    lang = await _lang_of(message.chat.id)
    reason = message.text.strip()
    if not reason:
        await message.answer(i18n.t("reason_empty", lang))
        return
    await state.update_data(reason=reason)
    data = await state.get_data()
    await state.set_state(IssuanceStates.confirming)
    summary = i18n.t(
        "issuance_summary",
        lang,
        warehouse=data["warehouse_name"],
        product=data["product_name"],
        qty=data["qty"],
        reason=reason,
    )
    await message.answer(
        summary, reply_markup=kb.confirm_cancel_keyboard("req_confirm", "req_cancel", lang)
    )


@router.callback_query(IssuanceStates.confirming, F.data == "req_cancel")
async def issuance_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    lang = await _lang_of(callback.message.chat.id)
    await state.clear()
    await callback.message.edit_text(i18n.t("issuance_cancelled", lang))
    await callback.answer()


@router.callback_query(IssuanceStates.confirming, F.data == "req_confirm")
async def issuance_confirm(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    async with SessionLocal() as session:
        user = await logic.find_user_by_chat_id(session, callback.message.chat.id)
        if user is None:
            await state.clear()
            await callback.message.edit_text(i18n.t_both("session_expired"))
            await callback.answer()
            return
        lang = user.language
        try:
            request = await logic.submit_issuance_request(
                session,
                employee_id=user.id,
                warehouse_id=data["warehouse_id"],
                product_id=data["product_id"],
                qty=Decimal(data["qty"]),
                reason=data["reason"],
            )
        except DomainError as exc:
            # §3 шаг 7: «отказ сервера — текст ошибки сервера как есть,
            # диалог не рвётся» — очищаем состояние, учитель начинает заново
            # через меню, ничего не падает. Сообщение сервера — на русском
            # (сервис не знает языка вызывающего), это осознанный компромисс.
            await state.clear()
            await callback.message.edit_text(exc.message)
            await callback.answer()
            return
        except Exception:  # noqa: BLE001 — бот не должен падать на неожиданной ошибке
            logger.exception("Ошибка при создании заявки из бота")
            await state.clear()
            await callback.message.edit_text(i18n.t("issuance_send_failed", lang))
            await callback.answer()
            return
    await state.clear()
    await callback.message.edit_text(i18n.t("issuance_sent", lang, number=request.number))
    await callback.answer()


# ══════════════════════ Расход денег (спека15 §4) ══════════════════════


@router.callback_query(ExpenseStates.choosing_category, F.data.startswith("cat:"))
async def expense_pick_category(callback: CallbackQuery, state: FSMContext) -> None:
    lang = await _lang_of(callback.message.chat.id)
    category_id = int(callback.data.split(":", 1)[1])
    async with SessionLocal() as session:
        category = await logic.get_expense_category(session, category_id)
    if category is None:
        await callback.answer(i18n.t("category_not_found", lang), show_alert=True)
        return
    await state.update_data(expense_category_id=category.id, expense_category_name=category.name)
    await state.set_state(ExpenseStates.entering_amount)
    await callback.message.edit_text(i18n.t("category_picked_ask_amount", lang, category=category.name))
    await callback.answer()


@router.message(ExpenseStates.entering_amount, F.text)
async def expense_enter_amount(message: Message, state: FSMContext) -> None:
    lang = await _lang_of(message.chat.id)
    amount = logic.parse_positive_decimal(message.text)
    if amount is None:
        await message.answer(i18n.t("amount_invalid", lang))
        return
    await state.update_data(amount=str(amount))
    await state.set_state(ExpenseStates.entering_description)
    await message.answer(i18n.t("expense_description_prompt", lang))


@router.message(ExpenseStates.entering_description, F.text)
async def expense_enter_description(message: Message, state: FSMContext) -> None:
    lang = await _lang_of(message.chat.id)
    description = message.text.strip()
    if not description:
        await message.answer(i18n.t("expense_description_empty", lang))
        return
    await state.update_data(description=description)
    await state.set_state(ExpenseStates.waiting_photo)
    await message.answer(i18n.t("expense_photo_prompt", lang))


@router.message(ExpenseStates.waiting_photo, F.photo)
async def expense_receive_photo(message: Message, state: FSMContext, bot: Bot) -> None:
    lang = await _lang_of(message.chat.id)
    photo = message.photo[-1]  # самое крупное разрешение
    file = await bot.get_file(photo.file_id)
    buffer = await bot.download_file(file.file_path)
    receipt_bytes = buffer.read()

    await state.update_data(receipt_bytes=receipt_bytes)
    data = await state.get_data()
    await state.set_state(ExpenseStates.confirming)
    summary = i18n.t(
        "expense_summary",
        lang,
        category=data["expense_category_name"],
        amount=data["amount"],
        description=data["description"],
    )
    await message.answer(
        summary, reply_markup=kb.confirm_cancel_keyboard("exp_confirm", "exp_cancel", lang)
    )


@router.message(ExpenseStates.waiting_photo)
async def expense_reject_non_photo(message: Message) -> None:
    """§4 шаг 4: «Не-фото ввод — переспрашивает»."""
    lang = await _lang_of(message.chat.id)
    await message.answer(i18n.t("expense_reject_non_photo", lang))


@router.callback_query(ExpenseStates.confirming, F.data == "exp_cancel")
async def expense_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    lang = await _lang_of(callback.message.chat.id)
    await state.clear()
    await callback.message.edit_text(i18n.t("expense_cancelled", lang))
    await callback.answer()


@router.callback_query(ExpenseStates.confirming, F.data == "exp_confirm")
async def expense_confirm(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    async with SessionLocal() as session:
        user = await logic.find_user_by_chat_id(session, callback.message.chat.id)
        if user is None:
            await state.clear()
            await callback.message.edit_text(i18n.t_both("session_expired"))
            await callback.answer()
            return
        lang = user.language
        try:
            expense = await logic.submit_cash_expense(
                session,
                user=user,
                expense_category_id=data["expense_category_id"],
                amount=Decimal(data["amount"]),
                description=data["description"],
                receipt_bytes=data["receipt_bytes"],
            )
        except DomainError as exc:
            # §4 шаг 6: «Ответ сервера (в т.ч. InsufficientFunds) — прямым
            # текстом» — включая InsufficientFunds, это тоже DomainError.
            # На русском (сервис не знает языка вызывающего) — тот же
            # осознанный компромисс, что и в issuance_confirm выше.
            await state.clear()
            await callback.message.edit_text(exc.message)
            await callback.answer()
            return
        except Exception:  # noqa: BLE001
            logger.exception("Ошибка при создании расхода из бота")
            await state.clear()
            await callback.message.edit_text(i18n.t("expense_send_failed", lang))
            await callback.answer()
            return
    await state.clear()
    await callback.message.edit_text(i18n.t("expense_sent", lang, amount=expense.amount))
    await callback.answer()


# ══════════════════════ IT-проблема (форвардинг в группу) ═════════════
# Вне спека15 — отдельная функция бота. Группа настраивается через экран
# «Интеграции» (PUT /admin/integrations/telegram/support-group →
# integration_settings.support_group_chat_id, не .env — тот же принцип, что
# токен бота, см. modules/admin/service.py). Бот должен состоять в группе
# БЕЗ прав администратора и с приватностью Telegram по умолчанию: тогда
# обычные сообщения участников группы до бота не доходят (Telegram сам их не
# доставляет непривилегированному боту) — доходят только команды и ответы
# (reply) НА СООБЩЕНИЯ БОТА, чего и требует эта функция.


def _is_group_reply(message: Message) -> bool:
    """Только ответ (reply) в группе/супергруппе — НЕ любое сообщение с
    reply_to_message: учитель в личном чате тоже может ответить на
    какое-то старое сообщение бота, это не должно перехватывать его диалог
    (см. FSM-хендлеры выше, которые к типу чата не привязаны)."""
    return message.chat.type in ("group", "supergroup") and message.reply_to_message is not None


@router.message(SupportStates.entering_message, F.text)
async def support_send_message(message: Message, state: FSMContext, bot: Bot) -> None:
    lang = await _lang_of(message.chat.id)
    text = message.text.strip()
    if not text:
        await message.answer(i18n.t("support_text_empty", lang))
        return

    async with SessionLocal() as session:
        group_chat_id = await IntegrationService(session).get_support_group_chat_id()
        if group_chat_id is None:
            await state.clear()
            await message.answer(i18n.t("support_not_configured", lang))
            return

        user = await logic.find_user_by_chat_id(session, message.chat.id)
        if user is None:
            await state.clear()
            await message.answer(i18n.t_both("session_expired"))
            return

        # Шапка для группы — ВСЕГДА на русском (см. докстринг модуля i18n):
        # группу читает персонал поддержки, не сотрудник; логика сохранена
        # ровно как была (logic.role_label — только ru).
        forward_text = (
            "🛠 IT-муаммо\n"
            f"👤 {user.full_name} ({logic.role_label(user.role)})\n"
            f"📞 {user.phone or '—'}\n\n"
            f"{text}"
        )
        try:
            sent = await bot.send_message(group_chat_id, forward_text)
        except Exception:  # noqa: BLE001 — бот не должен падать, если группа недоступна
            logger.exception("Не удалось переслать обращение IT-поддержки в группу")
            await state.clear()
            await message.answer(i18n.t("support_send_failed", lang))
            return

        await logic.create_support_message(
            session, user_id=user.id, message_text=text, group_message_id=sent.message_id
        )

    await state.clear()
    await message.answer(i18n.t("support_sent_ok", lang), reply_markup=await _main_menu(lang))


@router.message(_is_group_reply, F.text)
async def support_group_reply(message: Message, bot: Bot) -> None:
    """Кто-то в служебной группе ответил на пересланное обращение —
    находим автора по group_message_id, пересылаем ему ответ в личный чат
    (на ЕГО языке — шапка reply-уведомления, не сам текст ответа) и
    фиксируем факт ответа для журнала (GET /admin/support-messages)."""
    async with SessionLocal() as session:
        group_chat_id = await IntegrationService(session).get_support_group_chat_id()
        if group_chat_id is None or message.chat.id != group_chat_id:
            return
        record = await logic.find_support_message_by_group_message_id(
            session, message.reply_to_message.message_id
        )
        if record is None:
            return
        author = await session.get(User, record.user_id)
        if author is None or author.telegram_chat_id is None:
            return
        try:
            await bot.send_message(
                author.telegram_chat_id,
                i18n.t("support_reply_notice", author.language, text=message.text),
            )
        except Exception:  # noqa: BLE001 — сбой не должен ронять обработку группового чата
            logger.exception("Не удалось переслать ответ IT-поддержки учителю/работнику")
            return
        # Пишем в журнал ТОЛЬКО после успешной доставки — иначе «отвечено»
        # означало бы то, чего на самом деле не произошло.
        await logic.mark_support_message_replied(session, record, reply_text=message.text)


# ══════════════════════ Фолбэк ═══════════════════════════════════════


@router.message(StateFilter(None))
async def fallback(message: Message) -> None:
    """Любое другое сообщение вне диалога — направляем в меню, не молчим."""
    user = await _require_employee(message)
    if user is None:
        return
    await message.answer(
        i18n.t("fallback_choose_action", user.language),
        reply_markup=await _main_menu(user.language),
    )


# ══════════════════════ Общее ══════════════════════════════════════════


async def _kampus_service_link() -> str | None:
    """Ссылка на бот «Kampus service» из «Интеграций» — читается на каждый
    показ меню, поэтому смена ссылки в админке не требует рестарта бота."""
    async with SessionLocal() as session:
        return await IntegrationService(session).get_kampus_service_link()


async def _main_menu(lang: Language) -> ReplyKeyboardMarkup:
    return kb.main_menu_keyboard(lang, await _kampus_service_link())


async def _lang_of(chat_id: int) -> Language:
    """Язык уже привязанного пользователя ВНУТРИ диалога (FSM-хендлеры выше
    по потоку уже прошли ``_require_employee``, значит пользователь точно
    есть) — короткий помощник, чтобы не открывать сессию только за одним
    полем в каждом хендлере callback/текст-ввода состояния."""
    async with SessionLocal() as session:
        user = await logic.find_user_by_chat_id(session, chat_id)
    return user.language if user is not None else Language.ru
