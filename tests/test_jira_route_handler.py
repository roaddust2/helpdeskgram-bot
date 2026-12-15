from app.api import jira_route_handler as handler
from settings import JiraStatuses
from tests.helpers import FakeBot, FakeRequest, async_test


def status_payload(status):
    return {"changelog": {"items": [{"field": "status", "toString": status}]}}


def given_issue(db, issue_key="ABC-1", status="new"):
    user_id = db.insert_user(42, "Alex", "+12025550123", "en")
    db.insert_issue(user_id, issue_key)
    if status != "new":
        db.update_issue_status(issue_key, status)


@async_test
async def test_unknown_issue_is_ignored(db, monkeypatch):
    bot = FakeBot()
    monkeypatch.setattr(handler, "bot", bot)

    response = await handler.jira_issue_update(
        FakeRequest("ABC-404", status_payload(JiraStatuses.DONE))
    )

    assert response.status == 200
    assert bot.messages == []


@async_test
async def test_appointed_status_notifies_user(db, monkeypatch):
    given_issue(db)
    bot = FakeBot()
    monkeypatch.setattr(handler, "bot", bot)

    await handler.jira_issue_update(
        FakeRequest("ABC-1", status_payload(JiraStatuses.APPOINTED))
    )

    assert len(bot.messages) == 1
    assert bot.messages[0].chat_id == 42
    assert "ABC-1" in bot.messages[0].text
    assert db.get_issue("ABC-1")[1] == "appointed"


@async_test
async def test_in_progress_status_notifies_user(db, monkeypatch):
    given_issue(db)
    bot = FakeBot()
    monkeypatch.setattr(handler, "bot", bot)

    await handler.jira_issue_update(
        FakeRequest("ABC-1", status_payload(JiraStatuses.IN_PROGRESS))
    )

    assert len(bot.messages) == 1
    assert db.get_issue("ABC-1")[1] == "in_progress"


@async_test
async def test_done_status_sends_last_comment(db, monkeypatch):
    given_issue(db)
    bot = FakeBot()
    monkeypatch.setattr(handler, "bot", bot)

    async def fake_last_comment(issue_key):
        return "Fixed in build 42"

    monkeypatch.setattr(handler, "get_jira_issue_last_comment", fake_last_comment)

    await handler.jira_issue_update(
        FakeRequest("ABC-1", status_payload(JiraStatuses.DONE))
    )

    assert len(bot.messages) == 2
    assert bot.messages[1].text == "Fixed in build 42"
    assert db.get_issue("ABC-1")[1] == "done"


@async_test
async def test_done_status_without_comment(db, monkeypatch):
    given_issue(db)
    bot = FakeBot()
    monkeypatch.setattr(handler, "bot", bot)

    async def fake_last_comment(issue_key):
        return None

    monkeypatch.setattr(handler, "get_jira_issue_last_comment", fake_last_comment)

    await handler.jira_issue_update(
        FakeRequest("ABC-1", status_payload(JiraStatuses.DONE))
    )

    assert len(bot.messages) == 1
    assert db.get_issue("ABC-1")[1] == "done"


@async_test
async def test_unknown_status_is_ignored(db, monkeypatch):
    given_issue(db)
    bot = FakeBot()
    monkeypatch.setattr(handler, "bot", bot)

    await handler.jira_issue_update(
        FakeRequest("ABC-1", status_payload("Backlog"))
    )

    assert bot.messages == []
    assert db.get_issue("ABC-1")[1] == "new"


@async_test
async def test_completed_issue_is_not_notified_again(db, monkeypatch):
    given_issue(db, status="done")
    bot = FakeBot()
    monkeypatch.setattr(handler, "bot", bot)

    await handler.jira_issue_update(
        FakeRequest("ABC-1", status_payload(JiraStatuses.DONE))
    )

    assert bot.messages == []
