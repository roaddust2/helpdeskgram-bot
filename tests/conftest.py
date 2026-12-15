import os
import sqlite3

import pytest


# Settings are read on import, so the environment has to be prepared first
os.environ.setdefault("BOT_TOKEN", "123456789:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw")
os.environ.setdefault("DEFAULT_LOCALE", "en")
os.environ.setdefault("DEBUG", "false")
os.environ.setdefault("BASE_WEBHOOK_URL", "http://localhost:8080/")
os.environ.setdefault("JIRA_HOME", "http://jira.test")
os.environ.setdefault("JIRA_USERNAME", "jira-user")
os.environ.setdefault("JIRA_PASSWORD", "jira-password")
os.environ.setdefault("JIRA_PROJECT", "10000")
os.environ.setdefault("JIRA_ISSUE_TYPE", "10001")


# Same schema that app/main.py creates on startup
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER,
    first_name TEXT,
    phone_number TEXT,
    locale TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    issue_key TEXT,
    status TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_user_id ON issues(user_id);
"""


@pytest.fixture
def db(tmp_path, monkeypatch):
    """Provide app.db module pointed at an empty temporary database"""

    from app import db as db_module

    path = tmp_path / "helpdeskgram.db"
    monkeypatch.setattr(db_module, "DB_FILE", str(path))

    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    conn.close()

    return db_module


@pytest.fixture
def i18n_ctx():
    """Activate i18n context, required by gettext calls in handlers and keyboards"""

    from settings import i18n

    with i18n.context():
        i18n.ctx_locale.set("en")
        yield i18n


@pytest.fixture
def state():
    """Real FSM context backed by in-memory storage"""

    from aiogram.fsm.context import FSMContext
    from aiogram.fsm.storage.base import StorageKey
    from aiogram.fsm.storage.memory import MemoryStorage

    return FSMContext(
        storage=MemoryStorage(),
        key=StorageKey(bot_id=1, chat_id=42, user_id=42),
    )
