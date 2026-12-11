"""Экран «Рассылка в группы» админ-панели — тонкий HTTP-прокси к сервису notifier.

Сам сервис рассылки (каталог notifier/) АВТОНОМЕН: свой процесс, своё
JSON-хранилище, свои боты. Он не знает о PostgreSQL платформы и об основном
боте (app/bot). Этот модуль тоже НЕ трогает БД и модели — он только:

  1. пускает к экрану исключительно admin (JWT/RBAC платформы);
  2. подставляет X-Admin-Token сервиса на стороне сервера — секрет не уходит
     в браузер;
  3. переводит ошибки сервиса в конверт {code, message, details} (§6), чтобы
     фронт показывал их тем же applyApiError, что и везде.

Если notifier не поднят — 503 с понятным текстом, остальная платформа
продолжает работать.
"""

from typing import Any

import httpx
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.security import require_admin

router = APIRouter(
    prefix="/admin/group-notifier",
    tags=["admin: group notifier"],
    dependencies=[Depends(require_admin)],
)

# Точка подмены транспорта в тестах (httpx.MockTransport).
_transport: httpx.AsyncBaseTransport | None = None


def _error(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"code": code, "message": message, "details": {}})


def _detail_to_message(detail: Any) -> str:
    if isinstance(detail, str):
        return detail
    if isinstance(detail, list):  # ошибки валидации pydantic сервиса
        return "; ".join(str(d.get("msg", d)) if isinstance(d, dict) else str(d) for d in detail)
    return "Ошибка сервиса рассылки"


async def _forward(method: str, path: str, body: Any = None) -> Response:
    if not settings.notifier_admin_token:
        return _error(503, "notifier_not_configured", "Сервис рассылки не настроен (NOTIFIER_ADMIN_TOKEN)")
    try:
        async with httpx.AsyncClient(
            base_url=settings.notifier_url, timeout=30, transport=_transport
        ) as client:
            resp = await client.request(
                method,
                f"/api{path}",
                json=body,
                headers={"X-Admin-Token": settings.notifier_admin_token},
            )
    except httpx.HTTPError:
        return _error(503, "notifier_unavailable", "Сервис рассылки недоступен. Проверьте, что контейнер notifier запущен.")

    if resp.status_code == 204:
        return Response(status_code=204)
    try:
        data = resp.json()
    except ValueError:
        return _error(502, "notifier_bad_response", f"Некорректный ответ сервиса рассылки (HTTP {resp.status_code})")
    if resp.is_success:
        return JSONResponse(status_code=resp.status_code, content=data)
    if resp.status_code == 401:
        # 401 сервиса ≠ 401 пользователя: иначе фронт решил бы, что истёк JWT.
        return _error(502, "notifier_auth", "Неверный NOTIFIER_ADMIN_TOKEN у api и notifier")
    return _error(resp.status_code, "notifier_error", _detail_to_message(data.get("detail")))


async def _json(request: Request) -> Any:
    raw = await request.body()
    return await request.json() if raw else None


@router.get("/bots", summary="Боты рассылки")
async def list_bots() -> Response:
    return await _forward("GET", "/bots")


@router.post("/bots", summary="Добавить бота (токен проверяется в Telegram)")
async def add_bot(request: Request) -> Response:
    return await _forward("POST", "/bots", await _json(request))


@router.patch("/bots/{bot_id}", summary="Изменить бота: название, разрешённые отправители")
async def update_bot(bot_id: str, request: Request) -> Response:
    return await _forward("PATCH", f"/bots/{bot_id}", await _json(request))


@router.delete("/bots/{bot_id}", summary="Удалить бота вместе с его группами")
async def delete_bot(bot_id: str) -> Response:
    return await _forward("DELETE", f"/bots/{bot_id}")


@router.post("/bots/{bot_id}/categories", summary="Добавить тип проблемы")
async def add_category(bot_id: str, request: Request) -> Response:
    return await _forward("POST", f"/bots/{bot_id}/categories", await _json(request))


@router.delete("/bots/{bot_id}/categories/{category_id}", summary="Удалить тип проблемы")
async def delete_category(bot_id: str, category_id: str) -> Response:
    return await _forward("DELETE", f"/bots/{bot_id}/categories/{category_id}")


@router.get("/bots/{bot_id}/discover", summary="Группы, где бот недавно появлялся")
async def discover(bot_id: str) -> Response:
    return await _forward("GET", f"/bots/{bot_id}/discover")


@router.get("/groups", summary="Группы рассылки")
async def list_groups() -> Response:
    return await _forward("GET", "/groups")


@router.post("/groups", summary="Добавить группу")
async def add_group(request: Request) -> Response:
    return await _forward("POST", "/groups", await _json(request))


@router.delete("/groups/{group_id}", summary="Удалить группу")
async def delete_group(group_id: str) -> Response:
    return await _forward("DELETE", f"/groups/{group_id}")
