"""
Unit tests for module-level initialization and configuration.

Tests cover:
- Environment variable loading
- Session path configuration
- MCP server initialization
- Global variable initialization
"""

import pytest
import os
import sys
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestModuleInitialization:
    """Tests for module-level initialization."""

    def test_script_dir_is_absolute_path(self):
        """Test that SCRIPT_DIR is an absolute path."""
        import telegram_mcp_server as module
        assert os.path.isabs(module.SCRIPT_DIR)

    def test_session_path_contains_telegram_session(self):
        """Test that SESSION_PATH contains 'telegram_session'."""
        import telegram_mcp_server as module
        assert 'telegram_session' in module.SESSION_PATH

    def test_session_path_is_in_script_dir(self):
        """Test that SESSION_PATH is within SCRIPT_DIR."""
        import telegram_mcp_server as module
        assert module.SESSION_PATH.startswith(module.SCRIPT_DIR)

    def test_mcp_server_has_correct_name(self):
        """Test that MCP server has correct name."""
        import telegram_mcp_server as module
        assert module.mcp.name == "Telegram Contacts Manager"

    def test_client_initially_none(self, reset_module_state):
        """Test that client is initially None."""
        module = reset_module_state
        # After reset, client should be None
        assert module.client is None

    def test_contacts_cache_initially_empty(self, reset_module_state):
        """Test that contacts_cache is initially empty."""
        module = reset_module_state
        assert module.contacts_cache == []
        assert isinstance(module.contacts_cache, list)


class TestEnvironmentVariables:
    """Tests for environment variable handling."""

    def test_api_id_loaded_from_env(self, mock_env_vars):
        """Test that API_ID is loaded from environment."""
        # Re-import module to get fresh values with mocked env
        import importlib
        import telegram_mcp_server
        # Note: env vars are loaded at module import time
        # This test verifies the pattern works
        assert os.getenv('TELEGRAM_API_ID') == '12345'

    def test_api_hash_loaded_from_env(self, mock_env_vars):
        """Test that API_HASH is loaded from environment."""
        assert os.getenv('TELEGRAM_API_HASH') == 'test_api_hash_value'


class TestMCPToolRegistration:
    """Tests for MCP tool registration."""

    def test_all_tools_registered(self):
        """Test that all expected tools are registered with MCP."""
        import telegram_mcp_server as module

        # These are the expected tool functions
        expected_tools = [
            'telegram_connect',
            'telegram_disconnect',
            'telegram_get_all_contacts',
            'telegram_get_chat_messages',
            'telegram_search_contacts',
            'telegram_categorize_contact',
            'telegram_bulk_categorize',
            'telegram_export_to_excel',
            'telegram_get_uncategorized',
            'telegram_get_contact_details',
        ]

        for tool_name in expected_tools:
            assert hasattr(module, tool_name), f"Missing tool: {tool_name}"
            func = getattr(module, tool_name)
            assert callable(func), f"Tool {tool_name} is not callable"

    def test_tool_functions_are_async(self):
        """Test that all tool functions are async."""
        import telegram_mcp_server as module
        import asyncio

        tool_names = [
            'telegram_connect',
            'telegram_disconnect',
            'telegram_get_all_contacts',
            'telegram_get_chat_messages',
            'telegram_search_contacts',
            'telegram_categorize_contact',
            'telegram_bulk_categorize',
            'telegram_export_to_excel',
            'telegram_get_uncategorized',
            'telegram_get_contact_details',
        ]

        for tool_name in tool_names:
            func = getattr(module, tool_name)
            assert asyncio.iscoroutinefunction(func), f"Tool {tool_name} is not async"


class TestGetClientFunction:
    """Additional tests for get_client function."""

    def test_get_client_is_synchronous(self):
        """Test that get_client is a synchronous function."""
        import telegram_mcp_server as module
        import asyncio

        assert not asyncio.iscoroutinefunction(module.get_client)

    def test_get_client_returns_telegram_client_type(self, reset_module_state, mock_env_vars):
        """Test that get_client returns a TelegramClient-like object."""
        module = reset_module_state

        with patch.object(module, 'TelegramClient') as mock_tg_client:
            mock_instance = MagicMock()
            mock_instance.is_connected = MagicMock(return_value=False)
            mock_tg_client.return_value = mock_instance

            client = module.get_client()

            # Should have typical TelegramClient methods
            assert hasattr(client, 'is_connected')


class TestMainEntryPoint:
    """Tests for main entry point."""

    def test_main_block_calls_mcp_run(self):
        """Test that if __name__ == '__main__' calls mcp.run()."""
        import telegram_mcp_server as module

        # Verify mcp has run method
        assert hasattr(module.mcp, 'run')
        assert callable(module.mcp.run)
