"""Конфигурация из переменных окружения (без pydantic-settings — минимум зависимостей)."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    # Путь к JSON-хранилищу ботов и групп. В docker — на volume.
    data_file: Path
    # Токен доступа к API/панели. Пустой — сервис откажется стартовать
    # (без него любой в сети мог бы слать сообщения от имени ботов).
    admin_token: str
    telegram_api_base: str


def load_settings() -> Settings:
    return Settings(
        data_file=Path(os.getenv("NOTIFIER_DATA_FILE", "./data/notifier.json")),
        admin_token=os.getenv("NOTIFIER_ADMIN_TOKEN", ""),
        telegram_api_base=os.getenv("NOTIFIER_TELEGRAM_API", "https://api.telegram.org"),
    )
