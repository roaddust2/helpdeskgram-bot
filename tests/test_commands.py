from app.handlers import commands
from app.handlers.create_issue import CreateIssue
from tests.helpers import FakeCallback, FakeMessage, async_test


@async_test
async def test_cmd_start(i18n_ctx):
    message = FakeMessage()

    await commands.cmd_start(message)

    assert "Test User" in message.answers[0].text
    assert message.answers[0].reply_markup is not None


@async_test
async def test_cmd_cancel_clears_state(i18n_ctx, state):
    await state.set_state(CreateIssue.category)
    message = FakeMessage()

    await commands.cmd_cancel(message, state)

    assert await state.get_state() is None
    assert message.answers[0].text == "Process has been canceled."


@async_test
async def test_data_cancel_clears_state(i18n_ctx, state):
    await state.set_state(CreateIssue.description)
    callback = FakeCallback(data="cancel")

    await commands.data_cancel(callback, state)

    assert await state.get_state() is None
    assert callback.message.edits[0].text == "Process has been canceled."


@async_test
async def test_create_command_starts_fsm(i18n_ctx, state):
    message = FakeMessage()

    await commands.choose_category(message, state)

    assert await state.get_state() == CreateIssue.category.state
    assert (await state.get_data())["category_message_id"] == message.message_id + 1


@async_test
async def test_cmd_list_shows_active_issues(i18n_ctx, db):
    user_id = db.insert_user(42, "Alex", "+12025550123", "en")
    db.insert_issue(user_id, "ABC-1")
    db.insert_issue(user_id, "ABC-2")
    db.update_issue_status("ABC-2", "done")
    message = FakeMessage()

    await commands.cmd_list(message)

    texts = [answer.text for answer in message.answers]

    assert "ABC-1" in texts[0]
    assert "ABC-2" not in "".join(texts)
    assert len(texts) == 2


@async_test
async def test_cmd_list_without_issues(i18n_ctx, db):
    message = FakeMessage()

    await commands.cmd_list(message)

    assert message.answers[0].text == "No issues were found, want to create one?"


@async_test
async def test_data_list_shows_active_issues(i18n_ctx, db):
    user_id = db.insert_user(42, "Alex", "+12025550123", "en")
    db.insert_issue(user_id, "ABC-1")
    callback = FakeCallback(data="list")

    await commands.data_list(callback)

    assert callback.message.deleted is True
    assert "ABC-1" in callback.message.answers[0].text


@async_test
async def test_data_list_without_issues(i18n_ctx, db):
    callback = FakeCallback(data="list")

    await commands.data_list(callback)

    assert callback.message.answers[0].text == "No issues were found, want to create one?"


@async_test
async def test_exception_handler(i18n_ctx):
    message = FakeMessage()

    await commands.exception_handler(message)

    assert "Yokozuna Support bot" in message.answers[0].text
    assert message.answers[0].reply_markup is not None
