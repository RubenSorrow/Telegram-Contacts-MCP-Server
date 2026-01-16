"""
Unit tests for telegram_count_contacts() function.

Tests cover:
- Successful contact counting
- Auto-connect behavior
- Filtering bots
- Filtering non-user dialogs
- dialogs_cache population
- Output format
"""

import pytest
from unittest.mock import patch, MagicMock, AsyncMock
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


@pytest.mark.asyncio
class TestTelegramCountContacts:
    """Test suite for telegram_count_contacts function."""

    async def test_count_contacts_success(self, reset_module_state):
        """Test successful contact counting."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user1 = MockUser(id=1, first_name="Mario", username="mario")
        user2 = MockUser(id=2, first_name="Luigi", username="luigi")
        dialogs = [
            MockDialog(is_user=True, entity=user1),
            MockDialog(is_user=True, entity=user2),
        ]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_count_contacts()

            assert "📱" in result
            assert "2 contatti" in result
            assert len(module.dialogs_cache) == 2

    async def test_count_contacts_auto_connect(self, reset_module_state):
        """Test that function auto-connects when disconnected."""
        module = reset_module_state

        mock_client = AsyncMock()
        # is_connected() is called synchronously, so use MagicMock for it
        mock_client.is_connected = MagicMock(return_value=False)
        mock_client.connect = AsyncMock()
        mock_client.get_dialogs = AsyncMock(return_value=[])

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_count_contacts()

            mock_client.connect.assert_called_once()
            assert "0 contatti" in result

    async def test_count_contacts_filters_bots(self, reset_module_state):
        """Test that bot users are filtered out."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", bot=False)
        bot = MockUser(id=2, first_name="BotUser", bot=True)
        dialogs = [
            MockDialog(is_user=True, entity=user),
            MockDialog(is_user=True, entity=bot),
        ]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_count_contacts()

            assert "1 contatti" in result
            assert len(module.dialogs_cache) == 1

    async def test_count_contacts_filters_non_user_dialogs(self, reset_module_state):
        """Test that non-user dialogs (groups, channels) are filtered."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario")
        dialogs = [
            MockDialog(is_user=True, entity=user),
            MockDialog(is_user=False),  # Group/channel
        ]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_count_contacts()

            assert "1 contatti" in result
            assert len(module.dialogs_cache) == 1

    async def test_count_contacts_empty_dialogs(self, reset_module_state):
        """Test handling of empty dialogs list."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True
        mock_client.get_dialogs = AsyncMock(return_value=[])

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_count_contacts()

            assert "0 contatti" in result
            assert len(module.dialogs_cache) == 0

    async def test_count_contacts_updates_dialogs_cache(self, reset_module_state):
        """Test that dialogs_cache is properly updated."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user1 = MockUser(id=1, first_name="Mario")
        user2 = MockUser(id=2, first_name="Luigi")
        dialogs = [
            MockDialog(is_user=True, entity=user1),
            MockDialog(is_user=True, entity=user2),
        ]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        # Ensure cache is empty before
        assert len(module.dialogs_cache) == 0

        with patch.object(module, 'get_client', return_value=mock_client):
            await module.telegram_count_contacts()

            # Check cache structure
            assert len(module.dialogs_cache) == 2
            assert module.dialogs_cache[0].entity.first_name == "Mario"
            assert module.dialogs_cache[1].entity.first_name == "Luigi"

    async def test_count_contacts_output_format(self, reset_module_state):
        """Test the exact output format."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_count_contacts()

            assert "📱 Hai 1 contatti" in result
            assert "telegram_load_contacts_batch" in result

    async def test_count_contacts_many_contacts(self, reset_module_state):
        """Test counting many contacts."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        users = [MockUser(id=i, first_name=f"User{i}") for i in range(100)]
        dialogs = [MockDialog(is_user=True, entity=u) for u in users]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_count_contacts()

            assert "100 contatti" in result
            assert len(module.dialogs_cache) == 100
