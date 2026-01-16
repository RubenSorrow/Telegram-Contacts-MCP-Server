"""
Unit tests for get_client() function.

Tests cover:
- Singleton pattern behavior (client reuse)
- Client creation with correct parameters
- Global state management
"""

import pytest
from unittest.mock import patch, MagicMock
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestGetClient:
    """Test suite for the get_client function."""

    def test_get_client_creates_new_client_when_none(self, reset_module_state, mock_env_vars):
        """Test that get_client creates a new TelegramClient when global client is None."""
        module = reset_module_state

        with patch.object(module, 'TelegramClient') as mock_telegram_client:
            mock_instance = MagicMock()
            mock_telegram_client.return_value = mock_instance

            result = module.get_client()

            # Verify TelegramClient was called with correct arguments
            mock_telegram_client.assert_called_once_with(
                module.SESSION_PATH,
                module.API_ID,
                module.API_HASH
            )
            assert result == mock_instance
            assert module.client == mock_instance

    def test_get_client_returns_existing_client(self, reset_module_state):
        """Test that get_client returns existing client without creating new one."""
        module = reset_module_state
        existing_client = MagicMock()
        module.client = existing_client

        with patch.object(module, 'TelegramClient') as mock_telegram_client:
            result = module.get_client()

            # TelegramClient should NOT be called
            mock_telegram_client.assert_not_called()
            assert result == existing_client

    def test_get_client_singleton_pattern(self, reset_module_state, mock_env_vars):
        """Test that multiple calls return the same client instance (singleton)."""
        module = reset_module_state

        with patch.object(module, 'TelegramClient') as mock_telegram_client:
            mock_instance = MagicMock()
            mock_telegram_client.return_value = mock_instance

            # Call get_client multiple times
            result1 = module.get_client()
            result2 = module.get_client()
            result3 = module.get_client()

            # TelegramClient should only be instantiated once
            assert mock_telegram_client.call_count == 1
            assert result1 == result2 == result3

    def test_get_client_uses_correct_session_path(self, reset_module_state, mock_env_vars):
        """Test that get_client uses the correct session path from module."""
        module = reset_module_state

        with patch.object(module, 'TelegramClient') as mock_telegram_client:
            module.get_client()

            call_args = mock_telegram_client.call_args[0]
            assert call_args[0] == module.SESSION_PATH
            assert 'telegram_session' in call_args[0]

    def test_get_client_uses_env_variables(self, reset_module_state, mock_env_vars):
        """Test that get_client uses API_ID and API_HASH from environment."""
        module = reset_module_state

        with patch.object(module, 'TelegramClient') as mock_telegram_client:
            module.get_client()

            call_args = mock_telegram_client.call_args[0]
            # API_ID is second argument, API_HASH is third
            assert call_args[1] == module.API_ID
            assert call_args[2] == module.API_HASH


class TestGetClientEdgeCases:
    """Edge case tests for get_client function."""

    def test_get_client_with_none_api_id(self, reset_module_state):
        """Test behavior when API_ID is None."""
        module = reset_module_state
        original_api_id = module.API_ID
        module.API_ID = None

        with patch.object(module, 'TelegramClient') as mock_telegram_client:
            mock_instance = MagicMock()
            mock_telegram_client.return_value = mock_instance

            result = module.get_client()

            # Should still create client (TelegramClient will handle None)
            call_args = mock_telegram_client.call_args[0]
            assert call_args[1] is None

        module.API_ID = original_api_id

    def test_get_client_with_none_api_hash(self, reset_module_state):
        """Test behavior when API_HASH is None."""
        module = reset_module_state
        original_api_hash = module.API_HASH
        module.API_HASH = None

        with patch.object(module, 'TelegramClient') as mock_telegram_client:
            mock_instance = MagicMock()
            mock_telegram_client.return_value = mock_instance

            result = module.get_client()

            call_args = mock_telegram_client.call_args[0]
            assert call_args[2] is None

        module.API_HASH = original_api_hash

    def test_get_client_modifies_global_state(self, reset_module_state, mock_env_vars):
        """Test that get_client properly modifies global client variable."""
        module = reset_module_state

        # Verify initial state
        assert module.client is None

        with patch.object(module, 'TelegramClient') as mock_telegram_client:
            mock_instance = MagicMock()
            mock_telegram_client.return_value = mock_instance

            module.get_client()

            # Verify global state changed
            assert module.client is not None
            assert module.client == mock_instance
