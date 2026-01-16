"""
Unit tests for telegram_get_chat_messages() function.

Tests cover:
- Successful message retrieval
- Not connected state handling
- Contact not found handling
- Message formatting
- Search by username
- Search by name
- Message truncation
- Outgoing vs incoming messages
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
class TestTelegramGetChatMessages:
    """Test suite for telegram_get_chat_messages function."""

    async def test_get_chat_messages_auto_connect(self, reset_module_state):
        """Test that function auto-connects when disconnected."""
        module = reset_module_state

        mock_client = AsyncMock()
        # is_connected() is called synchronously, so use MagicMock for it
        mock_client.is_connected = MagicMock(return_value=False)
        mock_client.connect = AsyncMock()
        mock_client.get_dialogs = AsyncMock(return_value=[])

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("testuser")

            mock_client.connect.assert_called_once()
            assert "❌" in result  # Not found because no dialogs
            assert "non trovato" in result

    async def test_get_chat_messages_contact_not_found(self, reset_module_state):
        """Test when contact is not found."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True
        mock_client.get_dialogs = AsyncMock(return_value=[])

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("nonexistent")

            assert "❌" in result
            assert "Contatto" in result
            assert "non trovato" in result
            assert "nonexistent" in result

    async def test_get_chat_messages_by_username(self, reset_module_state):
        """Test finding contact by username."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", last_name="Rossi", username="mariorossi")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        messages = [
            MockMessage(text="Hello!", date=datetime(2024, 1, 15, 10, 30), out=False),
            MockMessage(text="Hi!", date=datetime(2024, 1, 15, 10, 31), out=True),
        ]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("mariorossi")

            assert "💬" in result
            assert "Mario Rossi" in result
            assert "Hello!" in result
            assert "Hi!" in result

    async def test_get_chat_messages_by_username_with_at_symbol(self, reset_module_state):
        """Test finding contact by username with @ prefix."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", username="mariorossi")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        messages = [MockMessage(text="Test", date=datetime(2024, 1, 15, 10, 30))]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("@mariorossi")

            assert "Mario" in result
            assert "Test" in result

    async def test_get_chat_messages_by_name(self, reset_module_state):
        """Test finding contact by full name."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", last_name="Rossi", username="other")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        messages = [MockMessage(text="Test", date=datetime(2024, 1, 15, 10, 30))]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("Mario Rossi")

            assert "Mario Rossi" in result

    async def test_get_chat_messages_case_insensitive(self, reset_module_state):
        """Test that search is case insensitive."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", last_name="Rossi", username="MarioRossi")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        messages = [MockMessage(text="Test", date=datetime(2024, 1, 15, 10, 30))]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("MARIOROSSI")

            assert "Mario" in result

    async def test_get_chat_messages_partial_match(self, reset_module_state):
        """Test partial matching of names/usernames."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", last_name="Rossi", username="mariorossi")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        messages = [MockMessage(text="Test", date=datetime(2024, 1, 15, 10, 30))]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("mario")

            assert "Mario" in result

    async def test_get_chat_messages_custom_limit(self, reset_module_state):
        """Test custom message limit."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        messages = [MockMessage(text=f"Msg {i}", date=datetime(2024, 1, 15, 10, i)) for i in range(50)]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages[:10]))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("mario", limit=10)

            mock_client.iter_messages.assert_called_once()
            call_args = mock_client.iter_messages.call_args
            assert call_args[1]['limit'] == 10

    async def test_get_chat_messages_outgoing_vs_incoming(self, reset_module_state):
        """Test correct labeling of outgoing vs incoming messages."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        messages = [
            MockMessage(text="From contact", date=datetime(2024, 1, 15, 10, 30), out=False),
            MockMessage(text="From me", date=datetime(2024, 1, 15, 10, 31), out=True),
        ]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("mario")

            assert "Mario: From contact" in result
            assert "Tu: From me" in result

    async def test_get_chat_messages_text_truncation(self, reset_module_state):
        """Test that long messages are truncated to 500 characters."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        long_text = "A" * 1000
        messages = [MockMessage(text=long_text, date=datetime(2024, 1, 15, 10, 30))]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("mario")

            # Message should be truncated
            assert "A" * 500 in result
            assert "A" * 501 not in result

    async def test_get_chat_messages_skip_empty_text(self, reset_module_state):
        """Test that messages without text are skipped."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        messages = [
            MockMessage(text="Visible", date=datetime(2024, 1, 15, 10, 30)),
            MockMessage(text=None, date=datetime(2024, 1, 15, 10, 31)),  # No text
            MockMessage(text="", date=datetime(2024, 1, 15, 10, 32)),  # Empty text
        ]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("mario")

            assert "Visible" in result

    async def test_get_chat_messages_date_format(self, reset_module_state):
        """Test date formatting in messages."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        messages = [
            MockMessage(text="Test", date=datetime(2024, 1, 15, 14, 30)),
        ]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("mario")

            assert "[2024-01-15 14:30]" in result

    async def test_get_chat_messages_message_without_date(self, reset_module_state):
        """Test handling of messages without date."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        msg = MockMessage(text="No date message")
        msg.date = None
        messages = [msg]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("mario")

            assert "No date message" in result
            assert "[]" in result  # Empty date brackets

    async def test_get_chat_messages_user_without_username(self, reset_module_state):
        """Test handling of user without username in output."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", last_name="Rossi", username=None)
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        messages = [MockMessage(text="Test", date=datetime(2024, 1, 15, 10, 30))]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("mario")

            assert "Mario Rossi" in result
            assert "@None" in result

    async def test_get_chat_messages_skips_non_user_dialogs(self, reset_module_state):
        """Test that non-user dialogs are skipped during search."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", username="mario")
        dialogs = [
            MockDialog(is_user=False),  # Group
            MockDialog(is_user=True, entity=user),
        ]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        messages = [MockMessage(text="Test", date=datetime(2024, 1, 15, 10, 30))]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("mario")

            assert "Mario" in result

    async def test_get_chat_messages_output_header_format(self, reset_module_state):
        """Test output header format."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", last_name="Rossi", username="mariorossi")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        messages = [MockMessage(text="Test", date=datetime(2024, 1, 15, 10, 30))]
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator(messages))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_get_chat_messages("mario")

            assert "💬 Chat con Mario Rossi (@mariorossi):" in result
