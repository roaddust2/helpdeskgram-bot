"""Minimal aiogram replacements, so handlers can be tested without Telegram."""

import asyncio
import functools
import io
from types import SimpleNamespace


def async_test(func):
    """Run a coroutine test function in a fresh event loop."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        return asyncio.run(func(*args, **kwargs))

    return wrapper


def make_photo(file_id="photo-1"):
    return SimpleNamespace(file_id=file_id)


def make_video(file_id="video-1", duration=30):
    return SimpleNamespace(file_id=file_id, duration=duration)


class FakeSession:
    def __init__(self):
        self.closed = False

    async def close(self):
        self.closed = True


class FakeBot:
    """Bot replacement covering methods used by the handlers"""

    def __init__(self, download_bytes=b"attachment", bot_id=1):
        self.id = bot_id
        self.session = FakeSession()
        self.webhook_url = None
        self.messages = []
        self.chat_actions = []
        self.deleted_messages = []
        self._download_bytes = download_bytes

    async def download(self, file_id):
        return io.BytesIO(self._download_bytes)

    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        self.messages.append(SimpleNamespace(chat_id=chat_id, text=text, reply_markup=reply_markup))

    async def send_chat_action(self, chat_id, action, **kwargs):
        self.chat_actions.append((chat_id, action))

    async def delete_message(self, chat_id, message_id):
        self.deleted_messages.append((chat_id, message_id))

    async def set_webhook(self, url, **kwargs):
        self.webhook_url = url

    async def delete_webhook(self, **kwargs):
        self.webhook_url = None


class FakeMessage:
    """Message replacement that records outgoing calls"""

    def __init__(self, chat_id=42, text=None, photo=None, video=None, contact=None,
                 bot=None, message_id=1):
        self.chat = SimpleNamespace(id=chat_id)
        self.from_user = SimpleNamespace(id=chat_id, full_name="Test User")
        self.message_id = message_id
        self.text = text
        self.photo = photo
        self.video = video
        self.contact = contact
        self.bot = bot or FakeBot()
        self.answers = []
        self.edits = []
        self.reply_markups = []
        self.deleted = False

    async def answer(self, text=None, reply_markup=None, **kwargs):
        self.answers.append(SimpleNamespace(text=text, reply_markup=reply_markup))
        return FakeMessage(chat_id=self.chat.id, bot=self.bot, message_id=self.message_id + 1)

    async def edit_text(self, text=None, reply_markup=None, **kwargs):
        self.edits.append(SimpleNamespace(text=text, reply_markup=reply_markup))
        return self

    async def edit_reply_markup(self, reply_markup=None, **kwargs):
        self.reply_markups.append(reply_markup)
        return self

    async def delete(self):
        self.deleted = True


class FakeCallback:
    """CallbackQuery replacement that records answers"""

    def __init__(self, data=None, message=None, from_user_id=42, bot=None):
        self.data = data
        self.message = message or FakeMessage()
        self.bot = bot or self.message.bot
        self.from_user = SimpleNamespace(id=from_user_id, full_name="Test User")
        self.answers = []

    async def answer(self, *args, **kwargs):
        self.answers.append((args, kwargs))


class FakeResponse:
    """aiohttp response replacement"""

    def __init__(self, status, payload=None, text=""):
        self.status = status
        self._payload = payload
        self._text = text

    async def json(self):
        return self._payload

    async def text(self):
        return self._text


class FakeRequestContext:
    def __init__(self, response):
        self._response = response

    async def __aenter__(self):
        return self._response

    async def __aexit__(self, *exc_info):
        return False


class FakeClientSession:
    """aiohttp.ClientSession replacement with a queue of prepared responses"""

    def __init__(self):
        self.queue = []
        self.calls = []

    def enqueue(self, status, payload=None, text=""):
        self.queue.append(FakeResponse(status, payload, text))

    def __call__(self, *args, **kwargs):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info):
        return False

    def post(self, **kwargs):
        self.calls.append(("post", kwargs))
        return FakeRequestContext(self.queue.pop(0))

    def get(self, **kwargs):
        self.calls.append(("get", kwargs))
        return FakeRequestContext(self.queue.pop(0))


class FakeRequest:
    """aiohttp web request replacement for the Jira webhook"""

    def __init__(self, issue_key, payload):
        self.match_info = {"issue_key": issue_key}
        self._payload = payload

    async def json(self):
        return self._payload
