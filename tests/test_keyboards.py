from settings import CATEGORIES
from app.keyboards import default


def test_create_issue_ikb(i18n_ctx):
    markup = default.create_issue_ikb()

    assert [button.callback_data for row in markup.inline_keyboard for button in row] == [
        "create_new_issue",
        "list",
    ]
    assert markup.inline_keyboard[0][0].text == "Create new issue"


def test_create_issue_manual_locale_ikb():
    markup = default.create_issue_manual_locale_ikb(locale="ru")

    assert markup.inline_keyboard[0][0].text == "Создать новую заявку"
    assert markup.inline_keyboard[1][0].text == "Мои заявки"
    assert markup.inline_keyboard[0][0].callback_data == "create_new_issue"


def test_confirm_issue_ikb(i18n_ctx):
    markup = default.confirm_issue_ikb()

    assert [button.callback_data for button in markup.inline_keyboard[0]] == ["cancel", "submit"]


def test_choose_category_ikb(i18n_ctx):
    markup = default.choose_category_ikb(CATEGORIES)

    callback_data = [row[0].callback_data for row in markup.inline_keyboard]

    assert callback_data == [value for _, value in CATEGORIES] + ["cancel"]


def test_share_contact_kb(i18n_ctx):
    markup = default.share_contact_kb()

    assert markup.keyboard[0][0].request_contact is True
    assert markup.keyboard[0][0].text == "Share your contact"


def test_skip_ikb(i18n_ctx):
    markup = default.skip_ikb()

    assert markup.inline_keyboard[0][0].callback_data == "skip"
    assert markup.inline_keyboard[0][0].text == "Skip"
