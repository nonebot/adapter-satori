import json

import pytest
from nonebug import App
from nonebot.drivers import Request, Response

import nonebot
from nonebot.adapters.satori import Bot, Adapter
from nonebot.adapters.satori.config import ClientInfo
from nonebot.adapters.satori.bot import Upload as SatoriUpload
from nonebot.adapters.satori.models import User, Login, LoginStatus


class DummySession:
    def __init__(self, payload: dict):
        self.payload = payload
        self.requests: list[Request] = []

    async def request(self, request: Request) -> Response:
        self.requests.append(request)
        return Response(200, content=json.dumps(self.payload).encode("utf-8"))


def _make_bot(adapter: Adapter, session: DummySession) -> Bot:
    bot = Bot(
        adapter=adapter,
        self_id="12345",
        login=Login(
            sn=0,
            adapter="test",
            status=LoginStatus.ONLINE,
            platform="test",
            user=User(id="12345", name="test"),
        ),
        info=ClientInfo(port=5140),
        proxy_urls=[],
    )
    bot.sess = session  # type: ignore[assignment]
    return bot


@pytest.mark.asyncio()
async def test_login_get_sends_empty_json_body(app: App):
    adapter: Adapter = nonebot.get_adapter(Adapter)
    session = DummySession(
        {
            "sn": 0,
            "adapter": "test",
            "status": 1,
            "platform": "test",
            "user": {"id": "12345", "name": "test"},
        }
    )
    bot = _make_bot(adapter, session)

    result = await bot.login_get()

    assert result.platform == "test"
    assert len(session.requests) == 1
    assert session.requests[0].method == "POST"
    assert str(session.requests[0].url).endswith("/v1/login.get")
    assert session.requests[0].json == {}


@pytest.mark.asyncio()
async def test_meta_get_sends_empty_json_body(app: App):
    adapter: Adapter = nonebot.get_adapter(Adapter)
    session = DummySession({"logins": [], "proxy_urls": []})
    bot = _make_bot(adapter, session)

    await bot.meta_get()

    assert len(session.requests) == 1
    assert session.requests[0].method == "POST"
    assert str(session.requests[0].url).endswith("/v1/meta")
    assert session.requests[0].json == {}


@pytest.mark.asyncio()
async def test_internal_without_kwargs_sends_empty_json_body(app: App):
    adapter: Adapter = nonebot.get_adapter(Adapter)
    session = DummySession({"ok": True})
    bot = _make_bot(adapter, session)

    result = await bot.internal(action="ping")

    assert result == {"ok": True}
    assert len(session.requests) == 1
    assert session.requests[0].json == {}


@pytest.mark.asyncio()
async def test_upload_create_keeps_json_none(app: App):
    adapter: Adapter = nonebot.get_adapter(Adapter)
    session = DummySession({"file": "upload://1"})
    bot = _make_bot(adapter, session)

    result = await bot.upload_create(file=SatoriUpload(b"abc", "image/png", "a.png"))

    assert result == {"file": "upload://1"}
    assert len(session.requests) == 1
    assert session.requests[0].json is None
    assert session.requests[0].files is not None
