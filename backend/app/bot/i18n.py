"""Двуязычный каталог текстов бота (вне спека15): ru | uz (лотин алифбоси).

Язык берётся из ``users.language`` (админ либо сам сотрудник, ``PATCH
/auth/me``) — определяет ТОЛЬКО то, что бот говорит СОТРУДНИКУ в личном
чате. Сообщение, которое бот пересылает в служебную группу IT-поддержки
(шапка «🛠 IT-муаммо / 👤 / 📞», см. handlers.py:support_send_message), —
всегда на русском: эту группу читает персонал поддержки, а не сотрудник,
написавший обращение, и у группы своего языка нет.

``t(key, lang, **kwargs)`` — ``.format(**kwargs)`` поверх выбранного языка;
если ключ не переведён на язык пользователя, тихо падаем на русский —
лучше показать русский текст, чем упасть с KeyError.
"""

from app.shared.enums import Language

_MESSAGES: dict[str, dict[str, str]] = {
    "start_need_phone": {
        "ru": "Здравствуйте! Чтобы начать работу, отправьте номер телефона кнопкой ниже.",
        "uz": "Assalomu alaykum! Ishni boshlash uchun pastdagi tugma orqali telefon raqamingizni yuboring.",
    },
    "inactive": {
        "ru": "Ваша учётная запись отключена. Обратитесь к администратору.",
        "uz": "Hisobingiz o'chirilgan. Administratorga murojaat qiling.",
    },
    "admin_only": {
        "ru": (
            "Этот бот предназначен только для сотрудников (учитель/работник). "
            "Администратор работает через веб-панель."
        ),
        "uz": (
            "Bu bot faqat xodimlar (o'qituvchi/ishchi) uchun. Administrator "
            "veb-panel orqali ishlaydi."
        ),
    },
    "chat_taken": {
        "ru": "Этот Telegram-аккаунт уже привязан к другому пользователю.",
        "uz": "Bu Telegram-akkaunt allaqachon boshqa foydalanuvchiga bog'langan.",
    },
    "session_expired": {
        "ru": "Сессия истекла. Отправьте /start и повторите.",
        "uz": "Sessiya muddati tugadi. /start yuboring va qaytadan urinib ko'ring.",
    },
    "support_not_configured": {
        "ru": "Функция IT-поддержки сейчас не настроена. Обратитесь к администратору напрямую.",
        "uz": "IT-yordam funksiyasi hozircha sozlanmagan. To'g'ridan-to'g'ri administratorga murojaat qiling.",
    },
    "support_send_failed": {
        "ru": "Не удалось отправить обращение. Попробуйте ещё раз позже.",
        "uz": "Murojaatni yuborib bo'lmadi. Birozdan keyin qayta urinib ko'ring.",
    },
    "greet_ok": {
        "ru": "Здравствуйте, {name}, вы авторизованы как {role}.",
        "uz": "Assalomu alaykum, {name}, siz {role} sifatida tizimga kirdingiz.",
    },
    "send_own_phone": {
        "ru": "Пожалуйста, отправьте СВОЙ номер телефона кнопкой ниже.",
        "uz": "Iltimos, pastdagi tugma orqali O'ZINGIZNING telefon raqamingizni yuboring.",
    },
    "phone_not_found": {
        "ru": "Ваш номер не найден в системе. Обратитесь к администратору.",
        "uz": "Raqamingiz tizimda topilmadi. Administratorga murojaat qiling.",
    },
    "bind_first": {
        "ru": "Сначала привяжите аккаунт: отправьте /start.",
        "uz": "Avval hisobni bog'lang: /start yuboring.",
    },
    "no_issuance_warehouses": {
        "ru": "Нет складов, доступных для заявки. Обратитесь к администратору.",
        "uz": "So'rov uchun mavjud omborlar yo'q. Administratorga murojaat qiling.",
    },
    "expense_forbidden": {
        "ru": "Вам не разрешено оформлять расход денег. Обратитесь к администратору.",
        "uz": "Sizga xarajat rasmiylashtirishga ruxsat berilmagan. Administratorga murojaat qiling.",
    },
    "no_expense_categories": {
        "ru": "Нет активных видов расхода. Обратитесь к администратору.",
        "uz": "Faol xarajat turlari yo'q. Administratorga murojaat qiling.",
    },
    "choose_warehouse": {"ru": "Выберите склад:", "uz": "Omborni tanlang:"},
    "choose_expense_category": {"ru": "Выберите вид расхода:", "uz": "Xarajat turini tanlang:"},
    "describe_problem": {
        "ru": "Опишите проблему одним сообщением:",
        "uz": "Muammoni bitta xabarda yozing:",
    },
    "warehouse_not_found": {
        "ru": "Склад не найден, попробуйте снова",
        "uz": "Ombor topilmadi, qaytadan urinib ko'ring",
    },
    "warehouse_picked_write_product": {
        "ru": "Склад: {warehouse}\nНапишите название товара:",
        "uz": "Ombor: {warehouse}\nMahsulot nomini yozing:",
    },
    "write_product_name": {
        "ru": "Напишите название товара текстом.",
        "uz": "Mahsulot nomini matn sifatida yozing.",
    },
    "nothing_found": {
        "ru": (
            "Ничего не найдено по названию. Попробуйте другое слово "
            "или посмотрите весь список:"
        ),
        "uz": (
            "Nom bo'yicha hech narsa topilmadi. Boshqa so'z bilan urinib "
            "ko'ring yoki to'liq ro'yxatni ko'ring:"
        ),
    },
    "hint_ai": {"ru": "Возможно, вы имели в виду:", "uz": "Ehtimol, siz shuni nazarda tutgandirsiz:"},
    "hint_similar": {"ru": "Похожие товары:", "uz": "O'xshash mahsulotlar:"},
    "product_list_empty": {"ru": "Список товаров пуст", "uz": "Mahsulotlar ro'yxati bo'sh"},
    "all_products_page": {
        "ru": "Все товары (стр. {page}/{pages}):",
        "uz": "Barcha mahsulotlar ({page}/{pages}-sahifa):",
    },
    "product_not_found": {
        "ru": "Товар не найден, попробуйте снова",
        "uz": "Mahsulot topilmadi, qaytadan urinib ko'ring",
    },
    "product_picked_ask_qty": {
        "ru": "Товар: {product}\nСколько? (число, больше нуля)",
        "uz": "Mahsulot: {product}\nNechta? (noldan katta son)",
    },
    "qty_invalid": {
        "ru": "Введите число больше нуля, например: 5",
        "uz": "Noldan katta son kiriting, masalan: 5",
    },
    "reason_prompt": {"ru": "Причина получения?", "uz": "Olish sababi?"},
    "reason_empty": {
        "ru": "Причина не может быть пустой. Напишите причину получения:",
        "uz": "Sabab bo'sh bo'lishi mumkin emas. Olish sababini yozing:",
    },
    "issuance_summary": {
        "ru": (
            "Проверьте заявку:\nСклад: {warehouse}\nТовар: {product}\n"
            "Количество: {qty}\nПричина: {reason}"
        ),
        "uz": (
            "So'rovni tekshiring:\nOmbor: {warehouse}\nMahsulot: {product}\n"
            "Miqdori: {qty}\nSababi: {reason}"
        ),
    },
    "issuance_cancelled": {"ru": "Заявка отменена.", "uz": "So'rov bekor qilindi."},
    "issuance_send_failed": {
        "ru": "Не удалось отправить заявку. Попробуйте ещё раз позже.",
        "uz": "So'rovni yuborib bo'lmadi. Birozdan keyin qayta urinib ko'ring.",
    },
    "issuance_sent": {
        "ru": "Заявка {number} отправлена, ждите выдачи.",
        "uz": "{number}-so'rov yuborildi, berilishini kuting.",
    },
    "category_not_found": {
        "ru": "Вид расхода не найден, попробуйте снова",
        "uz": "Xarajat turi topilmadi, qaytadan urinib ko'ring",
    },
    "category_picked_ask_amount": {
        "ru": "Вид расхода: {category}\nСумма в UZS?",
        "uz": "Xarajat turi: {category}\nSumma (UZS)?",
    },
    "amount_invalid": {
        "ru": "Введите сумму числом больше нуля, например: 50000",
        "uz": "Summani noldan katta son bilan kiriting, masalan: 50000",
    },
    "expense_description_prompt": {"ru": "Опишите расход:", "uz": "Xarajatni tavsiflang:"},
    "expense_description_empty": {
        "ru": "Описание не может быть пустым. Опишите расход:",
        "uz": "Tavsif bo'sh bo'lishi mumkin emas. Xarajatni tavsiflang:",
    },
    "expense_photo_prompt": {"ru": "Пришлите фото чека.", "uz": "Chek suratini yuboring."},
    "expense_summary": {
        "ru": (
            "Проверьте расход:\nВид расхода: {category}\nСумма: {amount} UZS\n"
            "Описание: {description}\nЧек: приложен"
        ),
        "uz": (
            "Xarajatni tekshiring:\nXarajat turi: {category}\nSumma: {amount} UZS\n"
            "Tavsif: {description}\nChek: biriktirilgan"
        ),
    },
    "expense_reject_non_photo": {
        "ru": "Пришлите именно фото чека (не текст, не документ, не файл).",
        "uz": "Aynan chek suratini yuboring (matn, hujjat yoki fayl emas).",
    },
    "expense_cancelled": {"ru": "Расход отменён.", "uz": "Xarajat bekor qilindi."},
    "expense_send_failed": {
        "ru": "Не удалось отправить расход. Попробуйте ещё раз позже.",
        "uz": "Xarajatni yuborib bo'lmadi. Birozdan keyin qayta urinib ko'ring.",
    },
    "expense_sent": {
        "ru": "Расход на {amount} UZS отправлен.",
        "uz": "{amount} UZS miqdorida xarajat yuborildi.",
    },
    "support_text_empty": {"ru": "Напишите текст проблемы.", "uz": "Muammo matnini yozing."},
    "support_sent_ok": {
        "ru": "✅ Обращение отправлено, ждите ответа.",
        "uz": "✅ Murojaat yuborildi, javobni kuting.",
    },
    "support_reply_notice": {
        "ru": "💬 Ответ по вашему обращению:\n\n{text}",
        "uz": "💬 Murojaatingizga javob:\n\n{text}",
    },
    "fallback_choose_action": {"ru": "Выберите действие в меню:", "uz": "Menyudan amalni tanlang:"},
    "kampus_service": {
        "ru": (
            "Kampus service — бот для сообщений о неисправностях в кампусе. "
            "Нажмите кнопку ниже, чтобы перейти 👇"
        ),
        "uz": (
            "Kampus service — kampusdagi nosozliklar haqida xabar berish boti. "
            "O'tish uchun quyidagi tugmani bosing 👇"
        ),
    },
}

_ROLE_LABELS: dict[str, dict[str, str]] = {
    "admin": {"ru": "администратор", "uz": "administrator"},
    "teacher": {"ru": "учитель", "uz": "o'qituvchi"},
    "worker": {"ru": "работник", "uz": "ishchi"},
}


def t(key: str, lang: Language, **kwargs: object) -> str:
    entry = _MESSAGES[key]
    template = entry.get(lang.value, entry["ru"])
    return template.format(**kwargs) if kwargs else template


def t_both(key: str, **kwargs: object) -> str:
    """До привязки аккаунта бот ещё не знает язык собеседника (строки
    users.language просто нет) — показываем ОБА варианта сразу, чтобы
    человек в любом случае понял, что делать дальше."""
    entry = _MESSAGES[key]
    ru = entry["ru"].format(**kwargs) if kwargs else entry["ru"]
    uz = entry["uz"].format(**kwargs) if kwargs else entry["uz"]
    return f"{ru}\n\n{uz}"


def role_label(role_value: str, lang: Language) -> str:
    """Сотруднику — переводимая метка роли. Не путать с
    ``app.bot.logic.role_label`` (только ru) — та используется в шапке
    сообщения ДЛЯ ГРУППЫ IT-поддержки, которая всегда на русском."""
    entry = _ROLE_LABELS.get(role_value, {})
    return entry.get(lang.value, entry.get("ru", role_value))
