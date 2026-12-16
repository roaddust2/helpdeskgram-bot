import sqlite3

from app import main as app_main
from settings import BASE_WEBHOOK_URL, WEBHOOK_PATH
from tests.helpers import FakeBot, async_test


@async_test
async def test_on_startup_sets_webhook():
    bot = FakeBot()

    await app_main.on_startup(bot)

    assert bot.webhook_url == f"{BASE_WEBHOOK_URL}{WEBHOOK_PATH}"


@async_test
async def test_on_shutdown_keeps_webhook():
    bot = FakeBot()
    bot.webhook_url = "http://localhost:8080/webhook"

    await app_main.on_shutdown(bot)

    assert bot.webhook_url == "http://localhost:8080/webhook"
    assert bot.session.closed


def test_main_creates_database(tmp_path, monkeypatch, i18n_ctx):
    monkeypatch.chdir(tmp_path)
    calls = []
    monkeypatch.setattr(app_main.web, "run_app", lambda *args, **kwargs: calls.append(kwargs))

    app_main.main()

    conn = sqlite3.connect(tmp_path / "helpdeskgram.db")
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    conn.close()

    assert {"users", "issues"} <= tables
    assert calls[0]["host"] == ["127.0.0.1"]
    assert calls[0]["port"] == app_main.WEB_SERVER_PORT


def test_get_web_server_hosts_single(monkeypatch):
    monkeypatch.setattr(app_main, "WEB_SERVER_HOST", "127.0.0.1")

    assert app_main.get_web_server_hosts() == ["127.0.0.1"]


def test_get_web_server_hosts_dual_stack(monkeypatch):
    monkeypatch.setattr(app_main, "WEB_SERVER_HOST", "0.0.0.0, ::")

    assert app_main.get_web_server_hosts() == ["0.0.0.0", "::"]
