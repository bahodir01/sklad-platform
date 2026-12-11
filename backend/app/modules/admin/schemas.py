"""Pydantic v2-схемы М7 «Интеграции» (спека15 §5а).

`integration_settings` — по одной строке на `kind` (`telegram` | `ai_search`,
модель — `modules/admin/models.py`). Секрет в открытом виде НИКОГДА не
возвращается ни в одной схеме — только `masked_secret`, вычисленный
`modules/admin/service.py` (расшифровка + маска), не `from_attributes`:
секрет в БД лежит зашифрованным, схема сама его не читает и не расшифровывает.

Отдельной схемы для `GET /admin/alerts` (`AdminAlert`/`AdminAlertsResponse`)
здесь нет — она уже объявлена прямо в `admin/router.py` (М7 «Уведомления»,
фича 13); эти классы её не трогают.
"""

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class IntegrationRead(BaseModel):
    """`GET /admin/integrations` — секрет отдан только маской.

    `__contract_table__ = None`: в 02-contract.json у `integration_settings`
    ВСЕ атрибуты помечены `api.create=false`/`api.update=false` (обновление —
    это сервисное действие «проверить и зашифровать», а не прямая запись
    столбца), а `masked_secret` вообще не столбец — это вычисляемое поле
    (расшифровка + маска в `admin/service.py`). Строгая построчная сверка
    get_single-флагов (которая потребовала бы `id`/`updated_by` в этой схеме)
    здесь бессмысленна по той же причине, что и `MoneyExpenseSubmission` в
    `cash/schemas.py`, — это осознанный конверт, а не проекция таблицы.
    """

    __contract_table__ = None

    kind: str
    display_name: str | None = None
    is_enabled: bool
    updated_at: dt.datetime
    masked_secret: str | None = Field(
        default=None,
        description="Маска секрета (напр. 123456:AAE••••1234); None — секрет ещё не задан",
    )
    support_group_chat_id: int | None = Field(
        default=None,
        description=(
            "Только для kind='telegram' (IT-поддержка бота, вне спека15): "
            "chat_id служебной группы для форвардинга обращений. Не секрет, "
            "отдаётся как есть (не маской)."
        ),
    )
    kampus_service_link: str | None = Field(
        default=None,
        description=(
            "Только для kind='telegram': ссылка https://t.me/<bot> на отдельный "
            "бот «Kampus service» — кнопка в меню бота. None — кнопки нет."
        ),
    )


class TelegramKampusServiceUpdate(BaseModel):
    """`PUT /admin/integrations/telegram/kampus-service` — бот «Kampus service»:
    @username, username или ссылка https://t.me/<bot>. Сервер приводит к
    ссылке. `None`/пусто — убрать кнопку из меню бота."""

    __contract_table__ = None

    link: str | None = Field(default=None, max_length=255)


class TelegramSupportGroupUpdate(BaseModel):
    """`PUT /admin/integrations/telegram/support-group` — chat_id служебной
    группы. `None` — очистить (кнопка «IT-проблема» в боте перестанет
    работать, ответит «функция не настроена»)."""

    __contract_table__ = None

    chat_id: int | None = None


class IntegrationUpdate(BaseModel):
    """`PUT /admin/integrations/{kind}` — новый секрет (bot-токен / API-ключ).

    `__contract_table__ = None` (см. `IntegrationRead` выше): `secret` — это
    ВХОДНОЙ открытый текст, который сервис проверяет (Telegram `getMe` / формат
    ключа) и лишь потом шифрует в `secret_encrypted`; прямого столбца `secret`
    не существует, а `secret_encrypted.api.update` в контракте — `false`.
    """

    __contract_table__ = None

    secret: str = Field(min_length=1, max_length=4096)


# ── Реквизиты бланков (print_settings, миграция 0012) ──────────────


class PrintSettingsRead(BaseModel):
    """`GET /admin/print-settings` — шапка «кому / от кого» и подпись бланков."""

    __contract_table__ = None
    model_config = ConfigDict(from_attributes=True)

    addressee_line1: str
    addressee_line2: str
    sender_line1: str
    sender_line2: str
    signer_position: str
    signer_name: str
    updated_at: dt.datetime


class PrintSettingsUpdate(BaseModel):
    """`PUT /admin/print-settings` — все поля обязательны: строка печатается
    на официальном бланке, пустая шапка/подпись недопустима."""

    __contract_table__ = None

    addressee_line1: str = Field(min_length=1, max_length=255)
    addressee_line2: str = Field(min_length=1, max_length=255)
    sender_line1: str = Field(min_length=1, max_length=255)
    sender_line2: str = Field(min_length=1, max_length=255)
    signer_position: str = Field(min_length=1, max_length=255)
    signer_name: str = Field(min_length=1, max_length=255)
