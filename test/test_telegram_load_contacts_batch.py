"""
Unit tests for telegram_load_contacts_batch() function.

Tests cover:
- Successful batch loading
- Auto-connect behavior
- dialogs_cache population if empty
- Bio retrieval (with and without bio)
- Last message date retrieval
- Contact data structure
- Progress output formatting
- Batch boundaries
- Duplicate prevention
- Rate limiting
"""

import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from datetime import datetime
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# Mock classes needed for testing
class MockUser:
    def __init__(self, id=123, first_name="Mario", last_name="Rossi", username="mariorossi", bot=False):
        self.id = id
        self.first_name = first_name
        self.last_name = last_name
        self.username = username
        self.bot = bot


class MockDialog:
    def __init__(self, is_user=True, entity=None):
        self.is_user = is_user
        self.entity = entity or MockUser()


class MockMessage:
    def __init__(self, text="Test message", date=None, out=False):
        self.text = text
        self.date = date or datetime(2024, 1, 15, 10, 30, 0)
        self.out = out


class MockFullUserInner:
    def __init__(self, about="This is a test bio"):
        self.about = about


class MockFullUser:
    def __init__(self, about="This is a test bio"):
        self.full_user = MockFullUserInner(about)


class MockAsyncIterator:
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


@pytest.mark.asyncio
class TestTelegramLoadContactsBatch:
    """Test suite for telegram_load_contacts_batch function."""

    async def test_load_contacts_batch_success(self, reset_module_state):
        """Test successful batch loading."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user1 = MockUser(id=1, first_name="Mario", last_name="Rossi", username="mario")
        user2 = MockUser(id=2, first_name="Luigi", last_name="Verdi", username="luigi")
        dialogs = [
            MockDialog(is_user=True, entity=user1),
            MockDialog(is_user=True, entity=user2),
        ]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        # Pre-populate dialogs_cache
        module.dialogs_cache = dialogs

        mock_full_user = MockFullUser(about="Test bio")

        async def mock_call(request):
            return mock_full_user
        mock_client.side_effect = mock_call
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                result = await module.telegram_load_contacts_batch(0, 2)

                assert "📥" in result
                assert "Caricati contatti 1-2" in result
                assert len(module.contacts_cache) == 2

    async def test_load_contacts_batch_auto_connect(self, reset_module_state):
        """Test that function auto-connects when disconnected."""
        module = reset_module_state

        mock_client = AsyncMock()
        # is_connected() is called synchronously, so use MagicMock for it
        mock_client.is_connected = MagicMock(return_value=False)
        mock_client.connect = AsyncMock()

        user = MockUser(id=1, first_name="Mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                await module.telegram_load_contacts_batch(0, 1)

                mock_client.connect.assert_called_once()

    async def test_load_contacts_batch_fetches_dialogs_if_cache_empty(self, reset_module_state):
        """Test that dialogs are fetched if dialogs_cache is empty."""
        module = reset_module_state
        module.dialogs_cache = []  # Empty cache

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", bot=False)
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                await module.telegram_load_contacts_batch(0, 1)

                mock_client.get_dialogs.assert_called_once()
                assert len(module.dialogs_cache) == 1

    async def test_load_contacts_batch_uses_existing_dialogs_cache(self, reset_module_state):
        """Test that existing dialogs_cache is used."""
        module = reset_module_state

        user = MockUser(id=1, first_name="Mario")
        existing_dialogs = [MockDialog(is_user=True, entity=user)]
        module.dialogs_cache = existing_dialogs

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True
        mock_client.get_dialogs = AsyncMock()  # Should not be called

        mock_full_user = MockFullUser(about="")
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                await module.telegram_load_contacts_batch(0, 1)

                mock_client.get_dialogs.assert_not_called()

    async def test_load_contacts_batch_bio_retrieval(self, reset_module_state):
        """Test that bio is correctly retrieved."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        module.dialogs_cache = dialogs

        mock_full_user = MockFullUser(about="Test bio content")

        async def mock_call(request):
            return mock_full_user
        mock_client.side_effect = mock_call
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                await module.telegram_load_contacts_batch(0, 1)

                assert module.contacts_cache[0]['bio'] == "Test bio content"

    async def test_load_contacts_batch_bio_truncation(self, reset_module_state):
        """Test that long bios are truncated to 300 characters."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        module.dialogs_cache = dialogs

        long_bio = "A" * 500
        mock_full_user = MockFullUser(about=long_bio)

        async def mock_call(request):
            return mock_full_user
        mock_client.side_effect = mock_call
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                await module.telegram_load_contacts_batch(0, 1)

                assert len(module.contacts_cache[0]['bio']) == 300

    async def test_load_contacts_batch_bio_failure(self, reset_module_state):
        """Test graceful handling of bio retrieval failure."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        module.dialogs_cache = dialogs

        mock_client.side_effect = Exception("API Error")

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                await module.telegram_load_contacts_batch(0, 1)

                # Bio should be empty on failure
                assert module.contacts_cache[0]['bio'] == ""

    async def test_load_contacts_batch_message_date_retrieval(self, reset_module_state):
        """Test that last message date is correctly retrieved."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        module.dialogs_cache = dialogs

        mock_full_user = MockFullUser(about="")
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                await module.telegram_load_contacts_batch(0, 1)

                assert module.contacts_cache[0]['last_message_date'] == "2024-01-15"

    async def test_load_contacts_batch_no_duplicate_contacts(self, reset_module_state):
        """Test that duplicate contacts are not added."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        module.dialogs_cache = dialogs

        # Pre-populate with same contact
        module.contacts_cache = [{'id': 1, 'first_name': 'Mario', 'last_name': '',
                                   'username': '@mario', 'bio': '', 'last_message_date': 'N/A',
                                   'category': '', 'company_protocol': '', 'notes': ''}]

        mock_full_user = MockFullUser(about="")
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                await module.telegram_load_contacts_batch(0, 1)

                # Should still be 1, not 2
                assert len(module.contacts_cache) == 1

    async def test_load_contacts_batch_progress_output(self, reset_module_state):
        """Test progress output format."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        users = [MockUser(id=i, first_name=f"User{i}") for i in range(10)]
        dialogs = [MockDialog(is_user=True, entity=u) for u in users]
        module.dialogs_cache = dialogs

        mock_full_user = MockFullUser(about="")
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                result = await module.telegram_load_contacts_batch(0, 5)

                assert "[5/10]" in result
                assert "50%" in result
                assert "➡️ Prossimo batch:" in result

    async def test_load_contacts_batch_last_batch(self, reset_module_state):
        """Test last batch output (no next batch suggestion)."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        users = [MockUser(id=i, first_name=f"User{i}") for i in range(5)]
        dialogs = [MockDialog(is_user=True, entity=u) for u in users]
        module.dialogs_cache = dialogs

        mock_full_user = MockFullUser(about="")
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                result = await module.telegram_load_contacts_batch(0, 5)

                assert "✅ Tutti i contatti caricati!" in result
                assert "➡️ Prossimo batch:" not in result

    async def test_load_contacts_batch_end_exceeds_total(self, reset_module_state):
        """Test that end is clamped to total dialogs."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        users = [MockUser(id=i, first_name=f"User{i}") for i in range(3)]
        dialogs = [MockDialog(is_user=True, entity=u) for u in users]
        module.dialogs_cache = dialogs

        mock_full_user = MockFullUser(about="")
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                result = await module.telegram_load_contacts_batch(0, 100)  # Way over total

                # Should only load 3 contacts
                assert len(module.contacts_cache) == 3
                assert "3/3" in result

    async def test_load_contacts_batch_contact_structure(self, reset_module_state):
        """Test that contact data structure is correct."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", last_name="Rossi", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        module.dialogs_cache = dialogs

        mock_full_user = MockFullUser(about="Test bio")

        async def mock_call(request):
            return mock_full_user
        mock_client.side_effect = mock_call
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                await module.telegram_load_contacts_batch(0, 1)

                contact = module.contacts_cache[0]
                assert contact['id'] == 123
                assert contact['first_name'] == "Mario"
                assert contact['last_name'] == "Rossi"
                assert contact['username'] == "@mario"
                assert contact['bio'] == "Test bio"
                assert contact['last_message_date'] == "2024-01-15"
                assert contact['category'] == ''
                assert contact['company_protocol'] == ''
                assert contact['notes'] == ''

    async def test_load_contacts_batch_user_without_username(self, reset_module_state):
        """Test handling of users without username."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", username=None)
        dialogs = [MockDialog(is_user=True, entity=user)]
        module.dialogs_cache = dialogs

        mock_full_user = MockFullUser(about="")
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                await module.telegram_load_contacts_batch(0, 1)

                assert module.contacts_cache[0]['username'] == "N/A"

    async def test_load_contacts_batch_rate_limiting(self, reset_module_state):
        """Test that rate limiting (sleep) is called for each contact."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        users = [MockUser(id=i, first_name=f"User{i}") for i in range(3)]
        dialogs = [MockDialog(is_user=True, entity=u) for u in users]
        module.dialogs_cache = dialogs

        mock_full_user = MockFullUser(about="")
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock) as mock_sleep:
                await module.telegram_load_contacts_batch(0, 3)

                # Sleep should be called once per contact
                assert mock_sleep.call_count == 3
                mock_sleep.assert_called_with(0.15)
