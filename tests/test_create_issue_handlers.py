from types import SimpleNamespace

import pytest

from app.handlers import create_issue as ci
from tests.helpers import FakeCallback, FakeMessage, async_test, make_photo, make_video


def contact(first_name="Alex", phone_number="+12025550123"):
    return SimpleNamespace(first_name=first_name, phone_number=phone_number)


async def filled_state(state, **extra):
    await state.set_state(ci.CreateIssue.attachments)
    await state.update_data(category="category1", description="Broken printer", **extra)


def test_build_issue_fields_truncates_long_summary():
    fields = ci._build_issue_fields(
        {"description": "a\nb" * 40, "category": "category1"},
        "Alex",
        "+12025550123",
    )

    assert fields["summary"].endswith("...")
    assert len(fields["summary"]) == 53
    assert "\n" not in fields["summary"]
    assert fields["project"] == {"id": "10000"}
    assert fields["issuetype"] == {"id": "10001"}
    assert fields["labels"] == ["category1", "Alex", "+12025550123"]


def test_build_issue_fields_keeps_short_summary():
    fields = ci._build_issue_fields({"description": "Short text"}, "Alex", "+12025550123")

    assert fields["summary"] == "Short text"
    assert fields["description"] == "Short text"


@async_test
async def test_choose_category_starts_fsm(i18n_ctx, state):
    callback = FakeCallback(data="create_new_issue")

    await ci.choose_category(callback, state)

    assert await state.get_state() == ci.CreateIssue.category.state
    assert (await state.get_data())["category_message_id"] == callback.message.message_id
    assert callback.message.edits[0].text == "Choose category:"
    assert callback.answers


@async_test
async def test_category_chosen(i18n_ctx, state):
    await state.set_state(ci.CreateIssue.category)
    await state.update_data(category_message_id=5)
    callback = FakeCallback(data="category1")

    await ci.category_chosen(callback, state)

    assert await state.get_state() == ci.CreateIssue.description.state
    assert (await state.get_data())["category"] == "category1"
    assert (await state.get_data())["category_message_id"] is None


@async_test
async def test_category_chosen_incorrectly_removes_old_keyboard(i18n_ctx, state):
    await state.set_state(ci.CreateIssue.category)
    await state.update_data(category_message_id=7)
    message = FakeMessage()

    await ci.category_chosen_incorrectly(message, state)

    assert message.bot.deleted_messages == [(42, 7)]
    assert "incorrect" in message.answers[0].text
    assert (await state.get_data())["category_message_id"] == message.message_id + 1


@async_test
async def test_category_chosen_incorrectly_without_saved_keyboard(i18n_ctx, state):
    await state.set_state(ci.CreateIssue.category)
    message = FakeMessage()

    await ci.category_chosen_incorrectly(message, state)

    assert message.bot.deleted_messages == []
    assert message.answers


@async_test
async def test_input_description(i18n_ctx, state):
    await state.set_state(ci.CreateIssue.description)
    message = FakeMessage(text="My printer is broken")

    await ci.input_description(message, state)

    assert (await state.get_data())["description"] == "My printer is broken"
    assert await state.get_state() == ci.CreateIssue.attachments.state
    assert message.answers[0].reply_markup is not None


@async_test
async def test_description_inputed_incorrectly(i18n_ctx):
    message = FakeMessage()

    await ci.description_inputed_incorrectly(message)

    assert message.answers[0].text == "You must provide a description:"


@async_test
async def test_add_photo_attachment(i18n_ctx, state):
    await filled_state(state)
    message = FakeMessage(photo=[make_photo()])

    await ci.add_attachments(message, message.bot, state)

    attachments = (await state.get_data())["attachments"]

    assert len(attachments) == 1
    assert attachments[0][1] == "photo-1.jpg"
    assert "1 of 5 added" in message.answers[0].text


@async_test
async def test_add_video_attachment(i18n_ctx, state):
    await filled_state(state)
    message = FakeMessage(video=make_video(duration=30))

    await ci.add_attachments(message, message.bot, state)

    attachments = (await state.get_data())["attachments"]

    assert attachments[0][1] == "video-1.mp4"


@async_test
async def test_add_too_long_video(i18n_ctx, state):
    await filled_state(state)
    message = FakeMessage(video=make_video(duration=120))

    await ci.add_attachments(message, message.bot, state)

    assert (await state.get_data()).get("attachments") is None
    assert "too long" in message.answers[0].text


@async_test
async def test_add_unsupported_attachment(i18n_ctx, state):
    await filled_state(state)
    message = FakeMessage()

    await ci.add_attachments(message, message.bot, state)

    assert "Only photo or video attachments are supported!" in message.answers[0].text


@async_test
async def test_fifth_attachment_with_known_contact_shows_summary(i18n_ctx, state, db):
    db.insert_user(42, "Alex", "+12025550123", "en")
    await filled_state(state, attachments=[(b"1", "a.jpg")] * 4)
    message = FakeMessage(photo=[make_photo()])

    await ci.add_attachments(message, message.bot, state)

    assert await state.get_state() == ci.CreateIssue.confirmation.state
    assert "Submit your request" in message.answers[0].text
    assert "+12025550123" in message.answers[0].text


@async_test
async def test_fifth_attachment_without_contact_asks_for_it(i18n_ctx, state, db):
    await filled_state(state, attachments=[(b"1", "a.jpg")] * 4)
    message = FakeMessage(photo=[make_photo()])

    await ci.add_attachments(message, message.bot, state)

    assert await state.get_state() == ci.CreateIssue.contact.state
    assert message.answers[0].text == "You have uploaded all attachments. Please, share your contact."


@async_test
async def test_attachment_limit_is_enforced(i18n_ctx, state, db):
    db.insert_user(42, "Alex", "+12025550123", "en")
    await filled_state(state, attachments=[(b"1", "a.jpg")] * 5)
    message = FakeMessage(photo=[make_photo()])

    await ci.add_attachments(message, message.bot, state)

    assert len((await state.get_data())["attachments"]) == 5
    assert "Submit your request" in message.answers[0].text


@async_test
async def test_skip_attachments_with_contact(i18n_ctx, state, db):
    db.insert_user(42, "Alex", "+12025550123", "en")
    await filled_state(state, attachments=[])
    callback = FakeCallback(data="skip")

    await ci.skip_attachments(callback, state)

    assert await state.get_state() == ci.CreateIssue.confirmation.state
    assert "Submit your request" in callback.message.edits[0].text
    assert callback.answers


@async_test
async def test_skip_attachments_without_contact(i18n_ctx, state, db):
    await filled_state(state)
    callback = FakeCallback(data="skip")

    await ci.skip_attachments(callback, state)

    assert await state.get_state() == ci.CreateIssue.contact.state
    assert callback.message.answers[0].text == "Please, share your contact"
    assert callback.answers


@async_test
async def test_confirm_request(i18n_ctx, state):
    await state.set_state(ci.CreateIssue.contact)
    await state.update_data(category="category1", description="Broken printer")
    message = FakeMessage(contact=contact())

    await ci.confirm_request(message, state)

    assert await state.get_state() == ci.CreateIssue.confirmation.state
    assert "Submit your request" in message.answers[0].text
    assert "+12025550123" in message.answers[0].text


@async_test
async def test_attachments_are_not_expected_after_contact(i18n_ctx):
    message = FakeMessage(photo=[make_photo()])

    await ci.add_attachments_exceeded(message, None)

    assert "already uploaded attachments" in message.answers[0].text


@async_test
async def test_text_is_not_expected_after_contact(i18n_ctx):
    message = FakeMessage(text="hello")

    await ci.add_attachments_exceeded_text(message, None)

    assert "Click the button below" in message.answers[0].text


@async_test
async def test_process_confirm_creates_issue(i18n_ctx, state, db, monkeypatch):
    await state.set_state(ci.CreateIssue.confirmation)
    await state.update_data(category="category1", description="Broken printer", contact=contact())
    callback = FakeCallback(message=FakeMessage())
    created = []

    async def fake_create_issue(fields):
        created.append(fields)
        return "ABC-1"

    monkeypatch.setattr(ci, "create_jira_issue", fake_create_issue)

    await ci.process_confirm(callback, state, i18n_ctx)

    assert created[0]["summary"] == "Broken printer"
    assert created[0]["labels"] == ["category1", "Alex", "+12025550123"]
    assert "ABC-1" in callback.message.edits[-1].text
    assert await state.get_state() is None
    assert db.get_issue("ABC-1") == (42, "new", "en")
    assert callback.answers


@async_test
async def test_process_confirm_uploads_attachments(i18n_ctx, state, db, monkeypatch):
    await state.set_state(ci.CreateIssue.confirmation)
    await state.update_data(
        category="category1",
        description="Broken printer",
        contact=contact(),
        attachments=[(b"1", "a.jpg")],
    )
    callback = FakeCallback(message=FakeMessage())
    uploaded = []

    async def fake_create_issue(fields):
        return "ABC-2"

    async def fake_upload(issue_key, attachments):
        uploaded.append((issue_key, attachments))

    monkeypatch.setattr(ci, "create_jira_issue", fake_create_issue)
    monkeypatch.setattr(ci, "upload_jira_issue_attachments", fake_upload)

    await ci.process_confirm(callback, state, i18n_ctx)

    assert uploaded[0][0] == "ABC-2"
    assert len(uploaded[0][1]) == 1


@async_test
async def test_process_confirm_reuses_existing_issue_key(i18n_ctx, state, db, monkeypatch):
    await state.set_state(ci.CreateIssue.confirmation)
    await state.update_data(
        category="category1",
        description="Broken printer",
        contact=contact(),
        issue_key="ABC-3",
    )
    callback = FakeCallback(message=FakeMessage())

    async def fake_create_issue(fields):
        raise AssertionError("issue must not be created twice")

    monkeypatch.setattr(ci, "create_jira_issue", fake_create_issue)

    await ci.process_confirm(callback, state, i18n_ctx)

    assert "ABC-3" in callback.message.edits[-1].text


@async_test
async def test_process_confirm_reports_jira_failure(i18n_ctx, state, db, monkeypatch):
    await state.set_state(ci.CreateIssue.confirmation)
    await state.update_data(category="category1", description="Broken printer", contact=contact())
    callback = FakeCallback(message=FakeMessage())

    async def failing_create_issue(fields):
        raise ci.JiraFailure

    monkeypatch.setattr(ci, "create_jira_issue", failing_create_issue)

    await ci.process_confirm(callback, state, i18n_ctx)

    assert "Something went wrong" in callback.message.edits[-1].text
    assert await state.get_state() == ci.CreateIssue.confirmation.state
    assert callback.answers


@async_test
async def test_process_cancel(i18n_ctx, state):
    await state.set_state(ci.CreateIssue.confirmation)
    callback = FakeCallback(data="cancel")

    await ci.process_cancel(callback, state)

    assert callback.message.edits[0].text == "Request canceled."
    assert await state.get_state() is None
    assert callback.answers


@pytest.mark.parametrize("category, expected", [("category1", "Category 1"), ("unknown", "Other")])
def test_format_summary_maps_category(i18n_ctx, category, expected):
    text = ci._format_summary({"category": category, "description": "D"}, "Alex", "+12025550123")

    assert expected in text
