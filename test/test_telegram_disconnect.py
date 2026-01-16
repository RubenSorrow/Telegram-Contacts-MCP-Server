"""
Unit tests for telegram_disconnect() function.

Tests cover:
- Successful disconnection
- Disconnection when not connected
- Global state cleanup
"""

import pytest
from unittest.mock import patch, MagicMock, AsyncMock
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.mark.asyncio
class TestTelegramDisconnect:
    """Test suite for telegram_disconnect function."""

    async def test_disconnect_when_connected(self, reset_module_state):
        """Test disconnection when client is connected."""
        module = reset_module_state

        # Set up connected client
        mock_client = AsyncMock()
        mock_client.disconnect = AsyncMock()
        module.client = mock_client

        result = await module.telegram_disconnect()

        mock_client.disconnect.assert_called_once()
        assert module.client is None
        assert "✅" in result
        assert "Disconnesso da Telegram" in result

    async def test_disconnect_when_not_connected(self, reset_module_state):
        """Test disconnection when client is None (not connected)."""
        module = reset_module_state

        # Ensure client is None
        module.client = None

        result = await module.telegram_disconnect()

        assert "⚠️" in result
        assert "Non eri connesso" in result

    async def test_disconnect_clears_global_client(self, reset_module_state):
        """Test that disconnect properly clears the global client variable."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.disconnect = AsyncMock()
        module.client = mock_client

        # Verify client exists before disconnect
        assert module.client is not None

        await module.telegram_disconnect()

        # Verify client is None after disconnect
        assert module.client is None

    async def test_disconnect_multiple_calls(self, reset_module_state):
        """Test multiple disconnect calls in sequence."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.disconnect = AsyncMock()
        module.client = mock_client

        # First disconnect
        result1 = await module.telegram_disconnect()
        assert "✅" in result1

        # Second disconnect (already disconnected)
        result2 = await module.telegram_disconnect()
        assert "⚠️" in result2

        # Third disconnect
        result3 = await module.telegram_disconnect()
        assert "⚠️" in result3

        # disconnect should only be called once
        assert mock_client.disconnect.call_count == 1


@pytest.mark.asyncio
class TestTelegramDisconnectEdgeCases:
    """Edge case tests for telegram_disconnect."""

    async def test_disconnect_with_truthy_client(self, reset_module_state):
        """Test that any truthy client value triggers disconnect."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.disconnect = AsyncMock()
        module.client = mock_client

        result = await module.telegram_disconnect()

        assert "✅" in result
        mock_client.disconnect.assert_called_once()

    async def test_disconnect_preserves_contacts_cache(self, reset_module_state, sample_contacts_cache):
        """Test that disconnect does not clear contacts cache."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.disconnect = AsyncMock()
        module.client = mock_client
        module.contacts_cache = sample_contacts_cache.copy()

        await module.telegram_disconnect()

        # contacts_cache should still have data
        assert len(module.contacts_cache) == len(sample_contacts_cache)


@pytest.mark.asyncio
class TestTelegramDisconnectReturnMessages:
    """Test return message formats for telegram_disconnect."""

    async def test_success_message_exact_format(self, reset_module_state):
        """Test exact format of success message."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.disconnect = AsyncMock()
        module.client = mock_client

        result = await module.telegram_disconnect()

        assert result == "✅ Disconnesso da Telegram"

    async def test_warning_message_exact_format(self, reset_module_state):
        """Test exact format of warning message."""
        module = reset_module_state
        module.client = None

        result = await module.telegram_disconnect()

        assert result == "⚠️ Non eri connesso"
