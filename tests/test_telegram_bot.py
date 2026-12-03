import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import telegram_bot


def _make_update(user_id: int, document=None):
    message = SimpleNamespace(
        reply_text=AsyncMock(),
        document=document,
    )
    user = SimpleNamespace(id=user_id)
    return SimpleNamespace(effective_user=user, message=message)


def test_telegram_bot_rejects_unauthorized_users(monkeypatch):
    monkeypatch.setenv("ALLOWED_TELEGRAM_USER_IDS", "12345")
    called = []
    monkeypatch.setattr(telegram_bot.requests, "get", lambda *a, **kw: called.append("get"))
    monkeypatch.setattr(telegram_bot.requests, "post", lambda *a, **kw: called.append("post"))

    update = _make_update(user_id=99999)
    context = SimpleNamespace(bot=SimpleNamespace())

    asyncio.run(telegram_bot.start(update, context))
    asyncio.run(telegram_bot.stats(update, context))
    asyncio.run(telegram_bot.export_google(update, context))
    asyncio.run(telegram_bot.handle_pdf(update, context))

    assert called == []
    assert update.message.reply_text.await_count == 4
    for call in update.message.reply_text.await_args_list:
        assert "Unauthorized" in call.args[0]


def test_telegram_bot_rejects_all_when_allowlist_empty(monkeypatch):
    monkeypatch.delenv("ALLOWED_TELEGRAM_USER_IDS", raising=False)
    update = _make_update(user_id=12345)
    context = SimpleNamespace(bot=SimpleNamespace())

    asyncio.run(telegram_bot.start(update, context))
    assert "Unauthorized" in update.message.reply_text.await_args.args[0]


def test_telegram_bot_offloads_requests_and_sends_auth_header(monkeypatch):
    monkeypatch.setenv("ALLOWED_TELEGRAM_USER_IDS", "12345")
    monkeypatch.setenv("API_AUTH_TOKEN", "bot-secret")

    thread_calls = []
    real_to_thread = asyncio.to_thread

    async def spy_to_thread(func, *args, **kwargs):
        thread_calls.append(func.__name__)
        return await real_to_thread(func, *args, **kwargs)

    monkeypatch.setattr(telegram_bot.asyncio, "to_thread", spy_to_thread)

    captured = {}

    class FakeResp:
        ok = True
        status_code = 200
        text = "{}"

        def raise_for_status(self):
            return None

        def json(self):
            return {
                "total_citations": 3,
                "application_count": 1,
                "petition_count": 1,
                "appeal_count": 1,
                "other_type_count": 0,
            }

    def fake_get(url, **kwargs):
        captured["url"] = url
        captured["headers"] = kwargs.get("headers")
        return FakeResp()

    monkeypatch.setattr(telegram_bot.requests, "get", fake_get)

    update = _make_update(user_id=12345)
    context = SimpleNamespace(bot=SimpleNamespace())
    asyncio.run(telegram_bot.stats(update, context))

    assert thread_calls == ["fake_get"]
    assert captured["headers"] == {"Authorization": "Bearer bot-secret"}
    assert "Total citations: 3" in update.message.reply_text.await_args.args[0]
