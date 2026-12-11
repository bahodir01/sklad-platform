"""Тесты с фейковым Telegram (httpx.MockTransport) — сеть не нужна."""

import asyncio
import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from notifier.config import Settings
from notifier.main import create_app
from notifier.poller import (
    TXT_CATEGORY_GONE,
    TXT_CHOOSE,
    TXT_EXPIRED,
    TXT_FAILED,
    TXT_SENT,
    TXT_START,
    PollerManager,
    Relay,
    hashtag,
)
from notifier.storage import DEFAULT_CATEGORIES, SeenChat, Storage
from notifier.telegram import TelegramClient

ADMIN = "test-admin-token"
GOOD_TOKEN = "111111:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
BAD_TOKEN = "222222:BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB"
H = {"X-Admin-Token": ADMIN}
SENDER = 777  # личный чат == user id в Telegram


class FakeTelegram:
    """Имитация Bot API: getMe/getChat/getUpdates/sendMessage/copyMessage/deleteWebhook."""

    def __init__(self) -> None:
        self.member_chats = {-1001: "Склад", -1002: "Бухгалтерия", -5: "Старая группа"}
        self.migrated = {-5: -1005}  # обычная группа → супергруппа
        self.kicked = {-1002}
        self.sent: list[tuple[int, str]] = []  # (chat_id, text) — sendMessage
        self.copied: list[tuple[int, int, int]] = []  # (to, from_chat, message_id)
        self.copy_reply_to: list[int | None] = []  # на какое сообщение копия — ответ
        self.copy_captions: list[str | None] = []  # подпись, заданная при копировании
        self.markups: list[Any] = []  # inline-клавиатура каждого sendMessage
        self.answered: list[tuple[str, str | None]] = []
        self.edited: list[tuple[int, int, str]] = []
        self.html: list[tuple[int, str]] = []  # sendMessage с parse_mode=HTML (шапки)
        self.updates: list[dict[str, Any]] = []
        self.offsets: list[int] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        _, bot_part, method = request.url.path.split("/")
        token = bot_part.removeprefix("bot")
        body = json.loads(request.content or b"{}")
        if token != GOOD_TOKEN:
            return httpx.Response(401, json={"ok": False, "error_code": 401, "description": "Unauthorized"})
        if method == "getMe":
            return self._ok({"id": 111111, "username": "sklad_notify_bot", "first_name": "Notify"})
        if method == "answerCallbackQuery":
            self.answered.append((body["callback_query_id"], body.get("text")))
            return self._ok(True)
        if method == "editMessageText":
            self.edited.append((body["chat_id"], body["message_id"], body["text"]))
            return self._ok(True)
        if method == "deleteWebhook":
            return self._ok(True)
        if method == "getChat":
            cid = body["chat_id"]
            if cid not in self.member_chats:
                return self._err(400, "Bad Request: chat not found")
            return self._ok({"id": cid, "title": self.member_chats[cid], "type": "supergroup"})
        if method == "getUpdates":
            self.offsets.append(body["offset"])
            batch = [u for u in self.updates if u["update_id"] >= body["offset"]]
            return self._ok(batch)
        if method in ("sendMessage", "copyMessage"):
            cid = body["chat_id"]
            if cid in self.migrated:
                return httpx.Response(400, json={
                    "ok": False, "error_code": 400,
                    "description": "Bad Request: group chat was upgraded to a supergroup chat",
                    "parameters": {"migrate_to_chat_id": self.migrated[cid]},
                })
            if cid in self.kicked:
                return self._err(403, "Forbidden: bot was kicked")
            if method == "sendMessage":
                self.sent.append((cid, body["text"]))
                self.markups.append((body.get("reply_markup") or {}).get("inline_keyboard"))
                if body.get("parse_mode") == "HTML":
                    self.html.append((cid, body["text"]))
                return self._ok({"message_id": 1000 + len(self.sent)})
            self.copied.append((cid, body["from_chat_id"], body["message_id"]))
            self.copy_reply_to.append((body.get("reply_parameters") or {}).get("message_id"))
            self.copy_captions.append(body.get("caption"))
            return self._ok({"message_id": len(self.copied)})
        return self._err(404, "Not Found")

    @staticmethod
    def _ok(result: object) -> httpx.Response:
        return httpx.Response(200, json={"ok": True, "result": result})

    @staticmethod
    def _err(code: int, desc: str) -> httpx.Response:
        return httpx.Response(code, json={"ok": False, "error_code": code, "description": desc})


def private_msg(update_id: int, message_id: int, *, text: str | None = None, user: int = SENDER, **extra: Any) -> dict:
    msg: dict[str, Any] = {
        "message_id": message_id,
        "chat": {"id": user, "type": "private"},
        "from": {"id": user, "first_name": "Ali", "last_name": "<Valiyev>", "username": "ali_v"},
        **extra,
    }
    if text is not None:
        msg["text"] = text
    return {"update_id": update_id, "message": msg}


@pytest.fixture
def fake() -> FakeTelegram:
    return FakeTelegram()


@pytest.fixture
def data_file(tmp_path: Path) -> Path:
    return tmp_path / "notifier.json"


def _settings(data_file: Path) -> Settings:
    return Settings(data_file=data_file, admin_token=ADMIN, telegram_api_base="https://tg.test")


@pytest.fixture
def client(fake: FakeTelegram, data_file: Path):
    app = create_app(_settings(data_file), transport=httpx.MockTransport(fake), start_pollers=False)
    with TestClient(app) as c:
        yield c


def _add_bot(client: TestClient, **extra: Any) -> dict:
    r = client.post("/api/bots", json={"token": GOOD_TOKEN, **extra}, headers=H)
    assert r.status_code == 201, r.text
    return r.json()


# ── API ─────────────────────────────────────────────────────────────


def test_requires_admin_token(client: TestClient) -> None:
    assert client.get("/api/bots").status_code == 401
    assert client.get("/api/bots", headers={"X-Admin-Token": "wrong"}).status_code == 401
    assert client.get("/api/bots", headers=H).status_code == 200


def test_refuses_to_start_without_admin_token(data_file: Path) -> None:
    with pytest.raises(RuntimeError):
        create_app(Settings(data_file=data_file, admin_token="", telegram_api_base="x"))


def test_add_bot_validates_token_and_masks_it(client: TestClient) -> None:
    bot = _add_bot(client)
    assert bot["username"] == "sklad_notify_bot"
    assert bot["name"] == "Notify"
    assert bot["allowed_user_ids"] == []
    assert GOOD_TOKEN not in json.dumps(bot)

    assert client.post("/api/bots", json={"token": BAD_TOKEN}, headers=H).status_code == 400
    assert client.post("/api/bots", json={"token": GOOD_TOKEN}, headers=H).status_code == 409


def test_patch_allowed_users(client: TestClient) -> None:
    bot = _add_bot(client)
    r = client.patch(f"/api/bots/{bot['id']}", json={"allowed_user_ids": [5, 5, 6]}, headers=H)
    assert r.status_code == 200 and r.json()["allowed_user_ids"] == [5, 6]
    assert client.patch("/api/bots/nope", json={"name": "x"}, headers=H).status_code == 404


def test_discover_returns_chats_seen_by_poller(client: TestClient) -> None:
    bot = _add_bot(client)
    store: Storage = client.app.state.storage
    asyncio.run(store.record_seen_chat(bot["id"], SeenChat(-1001, "Склад", "supergroup")))

    found = client.get(f"/api/bots/{bot['id']}/discover", headers=H).json()
    assert found == [{"chat_id": -1001, "title": "Склад", "type": "supergroup", "already_added": False}]

    r = client.post("/api/groups", json={"bot_id": bot["id"], "chat_id": -1001}, headers=H)
    assert r.status_code == 201 and r.json()["title"] == "Склад"
    assert client.post("/api/groups", json={"bot_id": bot["id"], "chat_id": -1001}, headers=H).status_code == 409
    assert client.post("/api/groups", json={"bot_id": bot["id"], "chat_id": -999}, headers=H).status_code == 400
    assert client.get(f"/api/bots/{bot['id']}/discover", headers=H).json()[0]["already_added"] is True


def test_delete_bot_cascades_groups_and_persists(client: TestClient, data_file: Path) -> None:
    bot = _add_bot(client)
    client.post("/api/groups", json={"bot_id": bot["id"], "chat_id": -1001}, headers=H)
    assert client.delete(f"/api/bots/{bot['id']}", headers=H).status_code == 204
    assert client.get("/api/groups", headers=H).json() == []
    assert json.loads(data_file.read_text(encoding="utf-8")) == {"bots": [], "groups": []}


# ── Автопересылка (Relay) ───────────────────────────────────────────


async def _relay_setup(fake: FakeTelegram, data_file: Path, groups=(-1001,), allowed=(), categories=False):
    """categories=False — у бота нет типов (сразу пересылка, без вопроса)."""
    http = httpx.AsyncClient(transport=httpx.MockTransport(fake))
    tg = TelegramClient("https://tg.test", http)
    store = Storage(data_file)
    bot = await store.add_bot("Notify", GOOD_TOKEN, "sklad_notify_bot", list(allowed))
    if not categories:
        for c in list(bot.categories):
            await store.delete_category(bot.id, c.id)
    for cid in groups:
        await store.add_group(f"g{cid}", cid, bot.id)
    return http, store, bot, Relay(store, tg)


async def test_private_message_is_copied_to_all_groups(fake: FakeTelegram, data_file: Path) -> None:
    http, store, bot, relay = await _relay_setup(fake, data_file, groups=(-1001, -5))
    # Видео-кружок: подписи у него не бывает (ограничение Telegram) — это
    # единственный случай «шапка + ответ», а не одно сообщение.
    await relay.handle(bot, private_msg(1, 42, video_note={"file_id": "x"}))
    assert sorted(fake.copied) == [(-1005, SENDER, 42), (-1001, SENDER, 42)]
    assert fake.sent[-1] == (SENDER, TXT_SENT)
    # В каждой группе — шапка «от кого», содержимое приходит ответом на неё.
    assert {c for c, _ in fake.html} == {-1001, -1005}
    header = fake.html[0][1]
    assert "@ali_v" in header
    assert "Valiyev" not in header and "Ali" not in header  # имя не показываем
    assert all(r is not None for r in fake.copy_reply_to)
    # Миграция группы запомнена.
    assert {g.chat_id for g in store.list_groups()} == {-1001, -1005}
    await http.aclose()


async def test_partial_failure_is_reported_to_sender(fake: FakeTelegram, data_file: Path) -> None:
    http, _, bot, relay = await _relay_setup(fake, data_file, groups=(-1001, -1002))
    await relay.handle(bot, private_msg(1, 7, text="hi"))
    assert [c for c, _ in fake.html] == [-1001]
    # Хотя бы одна группа получила — для отправителя обращение принято.
    assert fake.sent[-1] == (SENDER, TXT_SENT)
    await http.aclose()


async def test_nothing_delivered_tells_sender_to_retry(fake: FakeTelegram, data_file: Path) -> None:
    http, _, bot, relay = await _relay_setup(fake, data_file, groups=(-1002,))
    await relay.handle(bot, private_msg(1, 7, text="hi"))
    assert fake.html == [] and fake.sent[-1] == (SENDER, TXT_FAILED)
    await http.aclose()


async def test_not_allowed_sender_is_rejected(fake: FakeTelegram, data_file: Path) -> None:
    http, _, bot, relay = await _relay_setup(fake, data_file, allowed=(1,))
    await relay.handle(bot, private_msg(1, 7, text="spam"))
    assert fake.copied == []
    assert str(SENDER) in fake.sent[-1][1]
    await http.aclose()


async def test_start_command_is_not_forwarded(fake: FakeTelegram, data_file: Path) -> None:
    http, _, bot, relay = await _relay_setup(fake, data_file)
    await relay.handle(bot, private_msg(1, 1, text="/start"))
    assert fake.copied == [] and fake.sent[-1] == (SENDER, TXT_START)
    await http.aclose()


async def test_album_gets_single_confirmation(fake: FakeTelegram, data_file: Path) -> None:
    http, _, bot, relay = await _relay_setup(fake, data_file)
    for i in range(3):
        await relay.handle(bot, private_msg(i, 10 + i, photo=[{"file_id": "p"}], media_group_id="A1"))
    assert len(fake.copied) == 3
    assert fake.html == []  # отдельной шапки нет — она в подписи первого фото
    assert "Yangi murojaat" in fake.copy_captions[0]
    assert fake.copy_captions[1:] == [None, None]
    assert fake.copy_reply_to == [None, 1, 1]  # остальные — ответом на первое
    assert [x for x in fake.sent if x[0] == SENDER] == [(SENDER, TXT_SENT)]  # один ответ
    await http.aclose()


async def test_group_events_update_seen_chats(fake: FakeTelegram, data_file: Path) -> None:
    http, store, bot, relay = await _relay_setup(fake, data_file, groups=())
    chat = {"id": -1001, "title": "Склад", "type": "supergroup"}
    await relay.handle(bot, {"update_id": 1, "my_chat_member": {"chat": chat, "new_chat_member": {"status": "member"}}})
    assert [c.chat_id for c in store.get_bot(bot.id).seen_chats] == [-1001]
    # Сообщения из группы в другие группы не пересылаются.
    await relay.handle(bot, {"update_id": 2, "message": {"message_id": 3, "chat": chat, "text": "x"}})
    assert fake.copied == []
    await relay.handle(bot, {"update_id": 3, "my_chat_member": {"chat": chat, "new_chat_member": {"status": "kicked"}}})
    assert store.get_bot(bot.id).seen_chats == []
    await http.aclose()


# ── Цикл polling ────────────────────────────────────────────────────


async def test_poller_relays_and_persists_offset(fake: FakeTelegram, data_file: Path) -> None:
    http, store, bot, _ = await _relay_setup(fake, data_file)
    fake.updates = [private_msg(100, 5, text="Hello")]
    pm = PollerManager(store, TelegramClient("https://tg.test", http), idle_backoff=0.01)
    pm.sync()
    for _ in range(200):
        if store.get_bot(bot.id).offset == 101:
            break
        await asyncio.sleep(0.01)
    assert pm.status(bot.id).state == "running"
    await pm.stop_all()
    # Ровно одно сообщение в группе, без дублей: шапка + текст вместе.
    assert len(fake.html) == 1 and fake.html[0][0] == -1001 and fake.html[0][1].endswith("Hello")
    assert json.loads(data_file.read_text(encoding="utf-8"))["bots"][0]["offset"] == 101
    await http.aclose()


async def test_poller_starts_and_stops_with_bot_list(fake: FakeTelegram, data_file: Path) -> None:
    http = httpx.AsyncClient(transport=httpx.MockTransport(fake))
    store = Storage(data_file)
    pm = PollerManager(store, TelegramClient("https://tg.test", http), idle_backoff=0.01)
    bad = await store.add_bot("Bad", BAD_TOKEN, "bad_bot")
    pm.sync()
    for _ in range(200):
        if pm.status(bad.id).state == "error":
            break
        await asyncio.sleep(0.01)
    assert pm.status(bad.id).last_error == "Unauthorized"
    await store.delete_bot(bad.id)
    pm.sync()
    assert pm.status(bad.id).state == "stopped"
    await pm.stop_all()
    await http.aclose()


def test_sender_header_without_username() -> None:
    from notifier.poller import sender_header

    h = sender_header({"id": 5, "first_name": "Olim"})
    assert h == "📩 <b>Yangi murojaat</b>\n🔗 username yo'q"


async def test_text_arrives_as_one_message(fake: FakeTelegram, data_file: Path) -> None:
    http, _, bot, relay = await _relay_setup(fake, data_file)
    await relay.handle(bot, private_msg(1, 9, text="3-qavat <301> xonada chiroq yo'q"))
    assert fake.copied == []  # не копия, а одно новое сообщение
    assert len(fake.html) == 1
    cid, body = fake.html[0]
    assert cid == -1001 and "@ali_v" in body
    assert body.endswith("3-qavat &lt;301&gt; xonada chiroq yo'q")  # текст экранирован
    await http.aclose()


async def test_photo_header_goes_into_caption(fake: FakeTelegram, data_file: Path) -> None:
    http, _, bot, relay = await _relay_setup(fake, data_file)
    await relay.handle(bot, private_msg(1, 9, photo=[{"file_id": "p"}], caption="Eshik buzilgan"))
    assert fake.html == []  # отдельной шапки нет
    assert fake.copied == [(-1001, SENDER, 9)] and fake.copy_reply_to == [None]
    assert "@ali_v" in fake.copy_captions[0] and fake.copy_captions[0].endswith("Eshik buzilgan")
    await http.aclose()


async def test_too_long_caption_falls_back_to_header_and_reply(fake: FakeTelegram, data_file: Path) -> None:
    http, _, bot, relay = await _relay_setup(fake, data_file)
    await relay.handle(bot, private_msg(1, 9, photo=[{"file_id": "p"}], caption="x" * 1100))
    assert len(fake.html) == 1 and fake.copy_captions == [None]
    assert fake.copy_reply_to[0] is not None
    await http.aclose()


# ── Типы проблем ────────────────────────────────────────────────────


def callback(update_id: int, prompt_id: int, data: str) -> dict:
    return {"update_id": update_id, "callback_query": {
        "id": f"cb{update_id}", "data": data, "from": {"id": SENDER},
        "message": {"message_id": prompt_id, "chat": {"id": SENDER, "type": "private"}},
    }}


def _prompt(fake: FakeTelegram) -> tuple[int, list[list[dict]]]:
    """id и кнопки последнего вопроса «выберите тип»."""
    idx = max(i for i, (c, t) in enumerate(fake.sent) if c == SENDER and t == TXT_CHOOSE)
    return 1000 + idx + 1, fake.markups[idx]


def _cat_data(buttons: list[list[dict]], name: str) -> str:
    return next(b["callback_data"] for row in buttons for b in row if b["text"] == name)


def test_hashtag() -> None:
    assert hashtag("Elektr") == "#Elektr"
    assert hashtag("Suv toshqini") == "#Suv_toshqini"
    assert hashtag("Suv ta'minoti") == "#Suv_taminoti"
    assert hashtag("Eshik va deraza") == "#Eshik_va_deraza"
    assert hashtag("Kompyuter / texnika!") == "#Kompyuter_texnika"


async def test_asks_category_then_sends_with_hashtag(fake: FakeTelegram, data_file: Path) -> None:
    http, _, bot, relay = await _relay_setup(fake, data_file, categories=True)
    await relay.handle(bot, private_msg(1, 9, text="3-qavatda suv oqyapti"))
    # Пока тип не выбран — в группу ничего.
    assert fake.html == [] and fake.copied == []
    prompt_id, buttons = _prompt(fake)
    assert [b["text"] for row in buttons for b in row] == list(DEFAULT_CATEGORIES)
    assert all(len(row) <= 2 for row in buttons)

    await relay.handle(bot, callback(2, prompt_id, _cat_data(buttons, "Suv toshqini")))
    assert len(fake.html) == 1
    cid, body = fake.html[0]
    assert cid == -1001
    assert body.splitlines()[:3] == ["📩 <b>Yangi murojaat</b>", "#Suv_toshqini", "🔗 @ali_v"]
    assert body.endswith("3-qavatda suv oqyapti")
    assert fake.edited == [(SENDER, prompt_id, "✅ Muammo turi: Suv toshqini")]
    assert fake.answered == [("cb2", None)]
    assert fake.sent[-1] == (SENDER, TXT_SENT)
    await http.aclose()


async def test_album_and_extra_messages_form_one_report(fake: FakeTelegram, data_file: Path) -> None:
    http, _, bot, relay = await _relay_setup(fake, data_file, categories=True)
    for i in range(3):
        await relay.handle(bot, private_msg(i, 10 + i, photo=[{"file_id": "p"}], media_group_id="A1"))
    await relay.handle(bot, private_msg(4, 20, text="301-xona"))
    assert [t for c, t in fake.sent if c == SENDER] == [TXT_CHOOSE]  # один вопрос на всё
    prompt_id, buttons = _prompt(fake)
    await relay.handle(bot, callback(5, prompt_id, _cat_data(buttons, "Elektr")))
    # Первое фото — с шапкой в подписи, остальные 3 сообщения — ответом на него.
    assert [m for _, _, m in fake.copied] == [10, 11, 12, 20]
    assert "#Elektr" in fake.copy_captions[0]
    assert fake.copy_reply_to == [None, 1, 1, 1]
    # Поздний элемент того же альбома — ответом на якорь, без нового вопроса.
    await relay.handle(bot, private_msg(6, 13, photo=[{"file_id": "p"}], media_group_id="A1"))
    assert fake.copied[-1] == (-1001, SENDER, 13) and fake.copy_reply_to[-1] == 1
    assert [t for c, t in fake.sent if c == SENDER] == [TXT_CHOOSE, TXT_SENT]
    await http.aclose()


async def test_stale_button_is_rejected(fake: FakeTelegram, data_file: Path) -> None:
    http, _, bot, relay = await _relay_setup(fake, data_file, categories=True)
    await relay.handle(bot, private_msg(1, 9, text="x"))
    prompt_id, buttons = _prompt(fake)
    await relay.handle(bot, callback(2, prompt_id, _cat_data(buttons, "Lift")))
    await relay.handle(bot, callback(3, prompt_id, _cat_data(buttons, "Lift")))  # повторное нажатие
    assert len(fake.html) == 1  # без дубля
    assert fake.answered[-1] == ("cb3", TXT_EXPIRED)
    await http.aclose()


async def test_deleted_category_asks_again(fake: FakeTelegram, data_file: Path) -> None:
    http, store, bot, relay = await _relay_setup(fake, data_file, categories=True)
    await relay.handle(bot, private_msg(1, 9, text="x"))
    prompt_id, buttons = _prompt(fake)
    lift = next(c for c in bot.categories if c.name == "Lift")
    await store.delete_category(bot.id, lift.id)
    await relay.handle(bot, callback(2, prompt_id, _cat_data(buttons, "Lift")))
    assert fake.html == [] and fake.answered[-1] == ("cb2", TXT_CATEGORY_GONE)
    new_prompt, new_buttons = _prompt(fake)
    assert new_prompt != prompt_id and "Lift" not in [b["text"] for r in new_buttons for b in r]
    await relay.handle(bot, callback(3, new_prompt, _cat_data(new_buttons, "Boshqa")))
    assert "#Boshqa" in fake.html[0][1]
    await http.aclose()


def test_category_api(client: TestClient) -> None:
    bot = _add_bot(client)
    assert [c["name"] for c in bot["categories"]] == list(DEFAULT_CATEGORIES)
    r = client.post(f"/api/bots/{bot['id']}/categories", json={"name": "  Gaz   ta'minoti "}, headers=H)
    assert r.status_code == 201 and r.json()["name"] == "Gaz ta'minoti"
    assert client.post(f"/api/bots/{bot['id']}/categories", json={"name": "elektr"}, headers=H).status_code == 409
    assert client.post(f"/api/bots/{bot['id']}/categories", json={"name": "   "}, headers=H).status_code == 422
    cid = r.json()["id"]
    assert client.delete(f"/api/bots/{bot['id']}/categories/{cid}", headers=H).status_code == 204
    assert client.delete(f"/api/bots/{bot['id']}/categories/{cid}", headers=H).status_code == 404
    names = [c["name"] for c in client.get("/api/bots", headers=H).json()[0]["categories"]]
    assert "Gaz ta'minoti" not in names


def test_legacy_file_gets_default_categories_persisted(data_file: Path) -> None:
    data_file.write_text(json.dumps({"bots": [{
        "id": "b1", "name": "N", "token": GOOD_TOKEN, "username": "n_bot",
    }], "groups": []}), encoding="utf-8")
    first = Storage(data_file).get_bot("b1").categories
    assert [c.name for c in first] == list(DEFAULT_CATEGORIES)
    # id зафиксированы в файле — после «рестарта» те же (кнопки не протухнут).
    assert [c.id for c in Storage(data_file).get_bot("b1").categories] == [c.id for c in first]
