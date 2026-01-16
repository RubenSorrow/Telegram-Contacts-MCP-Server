"""
Unit tests for telegram_get_contact_details() function.

Tests cover:
- Not connected state handling
- Contact not found handling
- Successful retrieval
- Bio retrieval (success/failure)
- Message retrieval and formatting
- Output formatting
- Search by username and name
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
class TestTelegramGetContactDetails:
    """Test suite for telegram_get_contact_details function."""

    async def test_get_contact_details_auto_connect(self, reset_module_state):
        """Test that function auto-connects when disconnected."""
        module = reset_module_state

        mock_client = AsyncMock()
        # is_connected() is called synchronously, so use MagicMock for it
        mock_client.is_connected = MagicMock(return_value=False)
        mock_client.connect = AsyncMock()
        mock_client.get_dialogs = AsyncMock(return_value=[])

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("testuser")

            mock_client.connect.assert_called_once()
            assert "❌" in result  # Not found because no dialogs
            assert "non trovato" in result

    async def test_get_contact_details_contact_not_found(self, reset_module_state):
        """Test when contact is not found."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True
        mock_client.get_dialogs = AsyncMock(return_value=[])

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("nonexistent")

            assert "❌" in result
            assert "Contatto" in result
            assert "non trovato" in result
            assert "nonexistent" in result

    async def test_get_contact_details_success(self, reset_module_state):
        """Test successful contact details retrieval."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", last_name="Rossi", username="mariorossi")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="Test bio content")

        async def mock_call(request):
            return mock_full_user
        mock_client.side_effect = mock_call
        mock_client.return_value = mock_full_user

        messages = [
            MockMessage(text="Hello!", date=datetime(2024, 1, 15, 10, 30), out=False),
            MockMessage(text="Hi there!", date=datetime(2024, 1, 15, 10, 31), out=True),
        ]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("mario")

            assert "👤 DETTAGLI CONTATTO" in result
            assert "Mario Rossi" in result
            assert "@mariorossi" in result
            assert "ID: 123" in result
            assert "Test bio content" in result
            assert "💬 ULTIMI MESSAGGI" in result
            assert "Hello!" in result
            assert "Hi there!" in result

    async def test_get_contact_details_by_username(self, reset_module_state):
        """Test finding contact by username."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", username="mariorossi")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")
        mock_client.__call__ = AsyncMock(return_value=mock_full_user)

        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([]))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("@mariorossi")

            assert "Mario" in result

    async def test_get_contact_details_by_name(self, reset_module_state):
        """Test finding contact by name."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", last_name="Rossi", username="other")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")
        mock_client.__call__ = AsyncMock(return_value=mock_full_user)

        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([]))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("Mario Rossi")

            assert "Mario Rossi" in result

    async def test_get_contact_details_case_insensitive(self, reset_module_state):
        """Test case insensitive search."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", username="MarioRossi")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")
        mock_client.__call__ = AsyncMock(return_value=mock_full_user)

        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([]))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("MARIOROSSI")

            assert "Mario" in result

    async def test_get_contact_details_bio_retrieval_failure(self, reset_module_state):
        """Test graceful handling of bio retrieval failure."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        # Bio retrieval fails
        async def mock_call_fails(request):
            raise Exception("API Error")
        mock_client.side_effect = mock_call_fails

        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([]))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("mario")

            # Should still work, showing "Nessuna bio"
            assert "Mario" in result
            assert "Nessuna bio" in result

    async def test_get_contact_details_no_bio(self, reset_module_state):
        """Test contact without bio."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about=None)

        async def mock_call(request):
            return mock_full_user
        mock_client.side_effect = mock_call
        mock_client.return_value = mock_full_user

        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([]))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("mario")

            assert "Nessuna bio" in result

    async def test_get_contact_details_no_messages(self, reset_module_state):
        """Test contact with no messages."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="Bio")
        mock_client.__call__ = AsyncMock(return_value=mock_full_user)

        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([]))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("mario")

            assert "Nessun messaggio" in result

    async def test_get_contact_details_message_sender_labels(self, reset_module_state):
        """Test correct labeling of message senders."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")
        mock_client.__call__ = AsyncMock(return_value=mock_full_user)

        messages = [
            MockMessage(text="From contact", date=datetime(2024, 1, 15, 10, 30), out=False),
            MockMessage(text="From me", date=datetime(2024, 1, 15, 10, 31), out=True),
        ]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("mario")

            assert "Mario: From contact" in result
            assert "Tu: From me" in result

    async def test_get_contact_details_message_date_format(self, reset_module_state):
        """Test message date formatting (MM/DD HH:MM)."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")
        mock_client.__call__ = AsyncMock(return_value=mock_full_user)

        messages = [
            MockMessage(text="Test", date=datetime(2024, 1, 15, 14, 30)),
        ]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("mario")

            # Format should be MM/DD HH:MM
            assert "[01/15 14:30]" in result

    async def test_get_contact_details_message_without_date(self, reset_module_state):
        """Test handling of messages without date."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")
        mock_client.__call__ = AsyncMock(return_value=mock_full_user)

        msg = MockMessage(text="No date message")
        msg.date = None
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("mario")

            assert "No date message" in result
            assert "[]" in result  # Empty date

    async def test_get_contact_details_message_text_truncation(self, reset_module_state):
        """Test that message text is truncated to 300 characters."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")
        mock_client.__call__ = AsyncMock(return_value=mock_full_user)

        long_text = "A" * 500
        messages = [MockMessage(text=long_text, date=datetime(2024, 1, 15, 10, 30))]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("mario")

            # Should be truncated to 300 chars
            assert "A" * 300 in result
            assert "A" * 301 not in result

    async def test_get_contact_details_skips_messages_without_text(self, reset_module_state):
        """Test that messages without text are skipped."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")
        mock_client.__call__ = AsyncMock(return_value=mock_full_user)

        messages = [
            MockMessage(text="Visible", date=datetime(2024, 1, 15, 10, 30)),
            MockMessage(text=None, date=datetime(2024, 1, 15, 10, 31)),  # No text
        ]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("mario")

            assert "Visible" in result

    async def test_get_contact_details_user_without_username(self, reset_module_state):
        """Test handling of user without username."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", last_name="Rossi", username=None)
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")
        mock_client.__call__ = AsyncMock(return_value=mock_full_user)

        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([]))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("mario")

            assert "@N/A" in result

    async def test_get_contact_details_message_limit(self, reset_module_state):
        """Test that iter_messages is called with limit=15."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")
        mock_client.__call__ = AsyncMock(return_value=mock_full_user)

        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([]))

        with patch.object(module, 'get_client', return_value=mock_client):
            await module.telegram_get_contact_details("mario")

            mock_client.iter_messages.assert_called_once()
            call_args = mock_client.iter_messages.call_args
            assert call_args[1]['limit'] == 15


@pytest.mark.asyncio
class TestTelegramGetContactDetailsOutputFormat:
    """Test output format for telegram_get_contact_details."""

    async def test_output_structure(self, reset_module_state):
        """Test the overall output structure."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", last_name="Rossi", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="Test bio")
        mock_client.__call__ = AsyncMock(return_value=mock_full_user)

        messages = [MockMessage(text="Test msg", date=datetime(2024, 1, 15, 10, 30))]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_contact_details("mario")

            # Check structure
            assert "👤 DETTAGLI CONTATTO" in result
            assert "=" * 40 in result
            assert "Nome:" in result
            assert "Username:" in result
            assert "ID:" in result
            assert "Bio:" in result
            assert "💬 ULTIMI MESSAGGI" in result
