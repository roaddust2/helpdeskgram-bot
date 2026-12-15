import io

import aiohttp
import pytest

from app.api import jira_rest_api
from tests.helpers import FakeClientSession, async_test


SESSION = {"name": "JSESSIONID", "value": "session-value"}


@pytest.fixture
def jira(monkeypatch):
    """Patch aiohttp client with a fake session and reset the cached cookie"""

    session = FakeClientSession()
    monkeypatch.setattr(jira_rest_api.aiohttp, "ClientSession", session)
    monkeypatch.setattr(jira_rest_api, "SESSION_COOKIE", None)
    return jira_rest_api, session


def authenticate(session):
    session.enqueue(200, {"session": SESSION})


@async_test
async def test_get_jira_cookie_stores_session(jira):
    module, session = jira
    authenticate(session)

    assert await module.get_jira_cookie() == {"session": SESSION}
    assert module.SESSION_COOKIE == SESSION
    assert session.calls[0][1]["url"] == "http://jira.test/rest/auth/1/session"


@async_test
async def test_get_jira_cookie_returns_none_on_rejected_credentials(jira):
    module, session = jira
    session.enqueue(401, text="denied")

    assert await module.get_jira_cookie() is None
    assert module.SESSION_COOKIE is None


@async_test
async def test_create_jira_issue_reuses_session(jira):
    module, session = jira
    module.SESSION_COOKIE = SESSION
    session.enqueue(201, {"key": "ABC-1"})

    issue_key = await module.create_jira_issue({"summary": "Test"})

    assert issue_key == "ABC-1"
    method, call = session.calls[0]
    assert method == "post"
    assert call["url"] == "http://jira.test/rest/api/2/issue"
    assert call["headers"]["Cookie"] == "JSESSIONID=session-value"
    assert call["json"] == {"fields": {"summary": "Test"}}


@async_test
async def test_create_jira_issue_authenticates_without_cookie(jira):
    module, session = jira
    authenticate(session)
    session.enqueue(201, {"key": "ABC-2"})

    assert await module.create_jira_issue({}) == "ABC-2"
    assert len(session.calls) == 2


@async_test
async def test_create_jira_issue_retries_after_unauthorized(jira):
    module, session = jira
    module.SESSION_COOKIE = SESSION
    session.enqueue(401, text="expired")
    authenticate(session)
    session.enqueue(201, {"key": "ABC-3"})

    assert await module.create_jira_issue({}) == "ABC-3"
    assert len(session.calls) == 3


@async_test
async def test_create_jira_issue_fails_on_invalid_input(jira):
    module, session = jira
    module.SESSION_COOKIE = SESSION
    session.enqueue(400, text="invalid")

    with pytest.raises(module.JiraFailure):
        await module.create_jira_issue({})


@async_test
async def test_create_jira_issue_fails_on_server_error(jira):
    module, session = jira
    module.SESSION_COOKIE = SESSION
    session.enqueue(500, text="boom")

    with pytest.raises(module.JiraFailure):
        await module.create_jira_issue({})


@async_test
async def test_create_jira_issue_fails_when_authentication_fails(jira):
    module, session = jira
    session.enqueue(401, text="denied")

    with pytest.raises(module.JiraFailure):
        await module.create_jira_issue({})


@async_test
async def test_upload_attachments(jira):
    module, session = jira
    module.SESSION_COOKIE = SESSION
    session.enqueue(200, [{"id": "1"}])

    result = await module.upload_jira_issue_attachments(
        "ABC-1", [(io.BytesIO(b"data"), "photo.jpg")]
    )

    assert result == [{"id": "1"}]
    method, call = session.calls[0]
    assert call["url"] == "http://jira.test/rest/api/2/issue/ABC-1/attachments"
    assert call["headers"]["X-Atlassian-Token"] == "no-check"
    assert isinstance(call["data"], aiohttp.FormData)


@async_test
async def test_upload_attachments_refreshes_expired_session(jira):
    module, session = jira
    module.SESSION_COOKIE = SESSION
    session.enqueue(401, text="expired")
    authenticate(session)
    session.enqueue(200, [{"id": "2"}])

    assert await module.upload_jira_issue_attachments(
        "ABC-1", [(io.BytesIO(b"data"), "photo.jpg")]
    ) == [{"id": "2"}]


@async_test
async def test_upload_attachments_returns_none_when_forbidden(jira):
    module, session = jira
    module.SESSION_COOKIE = SESSION
    session.enqueue(403, text="forbidden")

    assert await module.upload_jira_issue_attachments(
        "ABC-1", [(io.BytesIO(b"data"), "photo.jpg")]
    ) is None


@async_test
async def test_upload_attachments_returns_none_when_issue_is_missing(jira):
    module, session = jira
    module.SESSION_COOKIE = SESSION
    session.enqueue(404, text="not found")

    assert await module.upload_jira_issue_attachments(
        "ABC-1", [(io.BytesIO(b"data"), "photo.jpg")]
    ) is None


@async_test
async def test_upload_attachments_returns_none_without_session(jira):
    module, session = jira
    session.enqueue(401, text="denied")

    assert await module.upload_jira_issue_attachments(
        "ABC-1", [(io.BytesIO(b"data"), "photo.jpg")]
    ) is None


@async_test
async def test_upload_attachments_fails_when_session_never_refreshes(jira):
    module, session = jira
    module.SESSION_COOKIE = SESSION
    session.enqueue(401, text="expired")
    session.enqueue(401, text="denied")

    with pytest.raises(module.JiraFailure):
        await module.upload_jira_issue_attachments(
            "ABC-1", [(io.BytesIO(b"data"), "photo.jpg")], retries=1
        )


@async_test
async def test_upload_attachments_fails_on_server_error(jira):
    module, session = jira
    module.SESSION_COOKIE = SESSION
    session.enqueue(500, text="boom")

    with pytest.raises(module.JiraFailure):
        await module.upload_jira_issue_attachments(
            "ABC-1", [(io.BytesIO(b"data"), "photo.jpg")]
        )


@async_test
async def test_get_last_comment_picks_the_newest_one(jira):
    module, session = jira
    module.SESSION_COOKIE = SESSION
    session.enqueue(200, {"comments": [
        {"created": "2025-01-01", "body": "first"},
        {"created": "2025-03-01", "body": "last"},
        {"created": "2025-02-01", "body": "middle"},
    ]})

    assert await module.get_jira_issue_last_comment("ABC-1") == "last"
    assert session.calls[0][1]["url"] == "http://jira.test/rest/api/2/issue/ABC-1/comment"


@async_test
async def test_get_last_comment_returns_none_without_comments(jira):
    module, session = jira
    module.SESSION_COOKIE = SESSION
    session.enqueue(200, {"comments": []})

    assert await module.get_jira_issue_last_comment("ABC-1") is None


@async_test
async def test_get_last_comment_returns_none_for_unknown_issue(jira):
    module, session = jira
    module.SESSION_COOKIE = SESSION
    session.enqueue(404, text="not found")

    assert await module.get_jira_issue_last_comment("ABC-1") is None


@async_test
async def test_get_last_comment_fails_on_server_error(jira):
    module, session = jira
    module.SESSION_COOKIE = SESSION
    session.enqueue(500, text="boom")

    with pytest.raises(module.JiraFailure):
        await module.get_jira_issue_last_comment("ABC-1")


@async_test
async def test_get_last_comment_returns_none_without_session(jira):
    module, session = jira
    session.enqueue(401, text="denied")

    assert await module.get_jira_issue_last_comment("ABC-1") is None
