"""
Pytest configuration and fixtures for telegram_mcp_server tests.
Contains all mocks, fixtures, and helper classes needed for comprehensive testing.
"""

import pytest
import asyncio
import sys
import os
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ============================================================================
# MOCK CLASSES - Simulating Telethon objects
# ============================================================================

class MockUser:
    """Mock Telegram User entity."""

    def __init__(
        self,
        id: int = 123456789,
        first_name: str = "Mario",
        last_name: str = "Rossi",
        username: str = "mariorossi",
        bot: bool = False
    ):
        self.id = id
        self.first_name = first_name
        self.last_name = last_name
        self.username = username
        self.bot = bot


class MockDialog:
    """Mock Telegram Dialog."""

    def __init__(
        self,
        is_user: bool = True,
        entity: MockUser = None
    ):
        self.is_user = is_user
        self.entity = entity or MockUser()


class MockMessage:
    """Mock Telegram Message."""

    def __init__(
        self,
        text: str = "Test message",
        date: datetime = None,
        out: bool = False
    ):
        self.text = text
        self.date = date or datetime(2024, 1, 15, 10, 30, 0)
        self.out = out


class MockFullUserInner:
    """Mock inner full_user object."""

    def __init__(self, about: str = "This is a test bio"):
        self.about = about


class MockFullUser:
    """Mock Full User response from GetFullUserRequest."""

    def __init__(self, about: str = "This is a test bio"):
        self.full_user = MockFullUserInner(about)


class MockTelegramClient:
    """
    Comprehensive mock for TelegramClient with all methods needed for testing.
    """

    def __init__(self, connected: bool = True, authorized: bool = True):
        self._connected = connected
        self._authorized = authorized
        self._dialogs = []
        self._messages = {}
        self._me = MockUser(id=999, first_name="Test", last_name="User", username="testuser")

    def is_connected(self) -> bool:
        return self._connected

    async def connect(self):
        self._connected = True

    async def disconnect(self):
        self._connected = False

    async def is_user_authorized(self) -> bool:
        return self._authorized

    async def get_me(self) -> MockUser:
        return self._me

    async def get_dialogs(self):
        return self._dialogs

    def set_dialogs(self, dialogs: list):
        self._dialogs = dialogs

    def set_messages(self, user_id: int, messages: list):
        self._messages[user_id] = messages

    def iter_messages(self, user_id: int, limit: int = 20):
        """Returns an async iterator over messages."""
        messages = self._messages.get(user_id, [])[:limit]
        return MockAsyncIterator(messages)

    async def __call__(self, request):
        """Handle API requests like GetFullUserRequest."""
        return MockFullUser()


class MockAsyncIterator:
    """Async iterator for mocking iter_messages and similar methods."""

    def __init__(self, items):
        self.items = items
        self.index = 0

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self.index >= len(self.items):
            raise StopAsyncIteration
        item = self.items[self.index]
        self.index += 1
        return item


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def mock_user():
    """Create a basic mock user."""
    return MockUser()


@pytest.fixture
def mock_user_no_username():
    """Create a mock user without username."""
    return MockUser(username=None)


@pytest.fixture
def mock_user_no_names():
    """Create a mock user with empty names."""
    return MockUser(first_name=None, last_name=None)


@pytest.fixture
def mock_bot_user():
    """Create a mock bot user."""
    return MockUser(id=111, first_name="Bot", username="testbot", bot=True)


@pytest.fixture
def mock_dialog(mock_user):
    """Create a basic mock dialog."""
    return MockDialog(entity=mock_user)


@pytest.fixture
def mock_dialog_non_user():
    """Create a non-user dialog (e.g., group)."""
    return MockDialog(is_user=False)


@pytest.fixture
def mock_message():
    """Create a basic mock message."""
    return MockMessage()


@pytest.fixture
def mock_message_outgoing():
    """Create an outgoing message."""
    return MockMessage(out=True, text="Outgoing message")


@pytest.fixture
def mock_message_no_text():
    """Create a message without text."""
    return MockMessage(text=None)


@pytest.fixture
def mock_message_no_date():
    """Create a message without date."""
    msg = MockMessage()
    msg.date = None
    return msg


@pytest.fixture
def mock_telegram_client():
    """Create a connected and authorized mock client."""
    return MockTelegramClient(connected=True, authorized=True)


@pytest.fixture
def mock_telegram_client_disconnected():
    """Create a disconnected mock client."""
    return MockTelegramClient(connected=False, authorized=False)


@pytest.fixture
def mock_telegram_client_unauthorized():
    """Create a connected but unauthorized mock client."""
    return MockTelegramClient(connected=True, authorized=False)


@pytest.fixture
def sample_contacts_cache():
    """Create a sample contacts cache for testing."""
    return [
        {
            'id': 1,
            'first_name': 'Mario',
            'last_name': 'Rossi',
            'username': '@mariorossi',
            'bio': 'Founder at TechCorp',
            'last_message_date': '2024-01-15',
            'category': 'Founder',
            'company_protocol': 'TechCorp',
            'notes': 'Met at conference'
        },
        {
            'id': 2,
            'first_name': 'Luigi',
            'last_name': 'Verdi',
            'username': '@luigiverdi',
            'bio': 'Software Developer',
            'last_message_date': '2024-01-10',
            'category': '',
            'company_protocol': '',
            'notes': ''
        },
        {
            'id': 3,
            'first_name': 'Anna',
            'last_name': 'Bianchi',
            'username': 'N/A',
            'bio': '',
            'last_message_date': 'N/A',
            'category': 'Investor',
            'company_protocol': 'VentureCapital',
            'notes': ''
        },
        {
            'id': 4,
            'first_name': 'Giuseppe',
            'last_name': '',
            'username': '@giuseppe',
            'bio': 'A very long bio that should be truncated when displayed. ' * 10,
            'last_message_date': '2024-01-01',
            'category': '',
            'company_protocol': '',
            'notes': ''
        }
    ]


@pytest.fixture
def empty_contacts_cache():
    """Empty contacts cache."""
    return []


@pytest.fixture
def sample_dialogs():
    """Create sample dialogs for testing."""
    return [
        MockDialog(is_user=True, entity=MockUser(id=1, first_name="Mario", last_name="Rossi", username="mariorossi")),
        MockDialog(is_user=True, entity=MockUser(id=2, first_name="Luigi", last_name="Verdi", username="luigiverdi")),
        MockDialog(is_user=True, entity=MockUser(id=3, first_name="Anna", last_name="Bianchi", username=None)),
        MockDialog(is_user=False),  # Non-user dialog (group/channel)
        MockDialog(is_user=True, entity=MockUser(id=5, first_name="Bot", username="botuser", bot=True)),  # Bot
    ]


@pytest.fixture
def sample_messages():
    """Create sample messages for testing."""
    return [
        MockMessage(text="Hello!", date=datetime(2024, 1, 15, 10, 30), out=False),
        MockMessage(text="Hi there!", date=datetime(2024, 1, 15, 10, 31), out=True),
        MockMessage(text=None, date=datetime(2024, 1, 15, 10, 32), out=False),  # No text
        MockMessage(text="Long message " * 100, date=datetime(2024, 1, 15, 10, 33), out=False),  # Long text
    ]


@pytest.fixture
def mock_env_vars(monkeypatch):
    """Set up mock environment variables."""
    monkeypatch.setenv('TELEGRAM_API_ID', '12345')
    monkeypatch.setenv('TELEGRAM_API_HASH', 'test_api_hash_value')


@pytest.fixture
def temp_excel_path(tmp_path):
    """Create a temporary path for Excel file testing."""
    return tmp_path / "test_export.xlsx"


@pytest.fixture
def reset_module_state():
    """Reset the module's global state before and after each test."""
    import telegram_mcp_server as module

    # Store original state
    original_client = module.client
    original_cache = module.contacts_cache.copy() if module.contacts_cache else []
    original_dialogs_cache = module.dialogs_cache.copy() if module.dialogs_cache else []

    # Reset before test
    module.client = None
    module.contacts_cache = []
    module.dialogs_cache = []

    yield module

    # Reset after test
    module.client = original_client
    module.contacts_cache = original_cache
    module.dialogs_cache = original_dialogs_cache


@pytest.fixture
def sample_dialogs_cache():
    """Create sample dialogs cache for testing batch loading."""
    return [
        MockDialog(is_user=True, entity=MockUser(id=1, first_name="Mario", last_name="Rossi", username="mariorossi")),
        MockDialog(is_user=True, entity=MockUser(id=2, first_name="Luigi", last_name="Verdi", username="luigiverdi")),
        MockDialog(is_user=True, entity=MockUser(id=3, first_name="Anna", last_name="Bianchi", username=None)),
    ]


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def create_mock_client_with_dialogs(dialogs: list, messages: dict = None) -> MockTelegramClient:
    """
    Helper to create a mock client with predefined dialogs and messages.

    Args:
        dialogs: List of MockDialog objects
        messages: Dict mapping user_id to list of MockMessage objects
    """
    client = MockTelegramClient()
    client.set_dialogs(dialogs)
    if messages:
        for user_id, msgs in messages.items():
            client.set_messages(user_id, msgs)
    return client


def create_categorization_json(items: list) -> str:
    """
    Helper to create JSON string for bulk categorization.

    Args:
        items: List of dicts with name, category, company, notes
    """
    import json
    return json.dumps(items)


# ============================================================================
# ASYNC TEST HELPERS
# ============================================================================

@pytest.fixture
def event_loop():
    """Create an event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()
