"""
Unit tests for telegram_connect() function.

Tests cover:
- Successful connection scenarios
- Unauthorized session handling
- Connection error handling
- Return message formats
"""

import pytest
from unittest.mock import patch, MagicMock, AsyncMock
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.mark.asyncio
class TestTelegramConnect:
    """Test suite for telegram_connect function."""

    async def test_connect_success_authorized(self, reset_module_state):
        """Test successful connection with authorized session."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.connect = AsyncMock()
        mock_client.is_user_authorized = AsyncMock(return_value=True)

        mock_me = MagicMock()
        mock_me.first_name = "Mario"
        mock_me.username = "mariorossi"
        mock_client.get_me = AsyncMock(return_value=mock_me)

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_connect()

            mock_client.connect.assert_called_once()
            mock_client.is_user_authorized.assert_called_once()
            mock_client.get_me.assert_called_once()

            assert "Connesso come: Mario (@mariorossi)" in result
            assert "✅" in result

    async def test_connect_unauthorized_session(self, reset_module_state):
        """Test connection with unauthorized session."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.connect = AsyncMock()
        mock_client.is_user_authorized = AsyncMock(return_value=False)

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_connect()

            mock_client.connect.assert_called_once()
            mock_client.is_user_authorized.assert_called_once()

            assert "❌" in result
            assert "Sessione non autorizzata" in result

    async def test_connect_exception_handling(self, reset_module_state):
        """Test that connection exceptions are caught and returned as error message."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.connect = AsyncMock(side_effect=Exception("Connection failed"))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_connect()

            assert "❌" in result
            assert "Errore connessione" in result
            assert "Connection failed" in result

    async def test_connect_network_error(self, reset_module_state):
        """Test handling of network-related errors."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.connect = AsyncMock(side_effect=ConnectionError("Network unreachable"))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_connect()

            assert "❌" in result
            assert "Network unreachable" in result

    async def test_connect_user_without_username(self, reset_module_state):
        """Test connection when user has no username."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.connect = AsyncMock()
        mock_client.is_user_authorized = AsyncMock(return_value=True)

        mock_me = MagicMock()
        mock_me.first_name = "Mario"
        mock_me.username = None
        mock_client.get_me = AsyncMock(return_value=mock_me)

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_connect()

            assert "✅" in result
            assert "Mario" in result
            assert "@None" in result  # Python str() of None

    async def test_connect_timeout_error(self, reset_module_state):
        """Test handling of timeout errors."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.connect = AsyncMock(side_effect=TimeoutError("Connection timed out"))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_connect()

            assert "❌" in result
            assert "Connection timed out" in result


@pytest.mark.asyncio
class TestTelegramConnectReturnFormats:
    """Test return message formats for telegram_connect."""

    async def test_success_message_format(self, reset_module_state):
        """Test the exact format of success message."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.connect = AsyncMock()
        mock_client.is_user_authorized = AsyncMock(return_value=True)

        mock_me = MagicMock()
        mock_me.first_name = "TestUser"
        mock_me.username = "testusername"
        mock_client.get_me = AsyncMock(return_value=mock_me)

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_connect()

            expected = "✅ Connesso come: TestUser (@testusername)"
            assert result == expected

    async def test_error_message_contains_exception_details(self, reset_module_state):
        """Test that error messages include exception details."""
        module = reset_module_state

        mock_client = AsyncMock()
        error_msg = "Specific error message with details"
        mock_client.connect = AsyncMock(side_effect=Exception(error_msg))

        with patch.object(module, 'get_client', return_value=mock_client):
            result = await module.telegram_connect()

            assert error_msg in result
            assert "❌ Errore connessione:" in result
