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
async def test_on_shutdown_removes_webhook():
    bot = FakeBot()
    bot.webhook_url = "http://localhost:8080/webhook"

    await app_main.on_shutdown(bot)

    assert bot.webhook_url is None
    assert bot.session.closed


def test_main_creates_database(tmp_path, monkeypatch, i18n_ctx):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(app_main.web, "run_app", lambda *args, **kwargs: None)

    app_main.main()

    conn = sqlite3.connect(tmp_path / "helpdeskgram.db")
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    conn.close()

    assert {"users", "issues"} <= tables
