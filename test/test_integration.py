"""
Integration tests for telegram_mcp_server.

Tests cover:
- End-to-end workflows
- State management across multiple function calls
- Cache consistency
- Global state interactions

Note: Updated to reflect the new workflow:
1. telegram_count_contacts() - counts contacts and populates dialogs_cache
2. telegram_load_contacts_batch() - loads contacts in batches
3. telegram_get_all_contacts() - reads from contacts_cache
"""

import pytest
import json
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
class TestIntegrationWorkflows:
    """Integration tests for common workflows."""

    async def test_connect_count_load_search_workflow(self, reset_module_state):
        """Test typical workflow: connect -> count -> load batch -> search."""
        module = reset_module_state

        # Setup mock client
        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        # Connect mock
        mock_client.connect = AsyncMock()
        mock_client.is_user_authorized = AsyncMock(return_value=True)
        mock_me = MagicMock()
        mock_me.first_name = "TestUser"
        mock_me.username = "testuser"
        mock_client.get_me = AsyncMock(return_value=mock_me)

        # Contacts mock
        user1 = MockUser(id=1, first_name="Mario", last_name="Rossi", username="mario")
        user2 = MockUser(id=2, first_name="Luigi", last_name="Verdi", username="luigi")
        dialogs = [
            MockDialog(is_user=True, entity=user1),
            MockDialog(is_user=True, entity=user2),
        ]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="Test bio")

        async def mock_call(request):
            return mock_full_user
        mock_client.side_effect = mock_call
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch.object(module, 'client', mock_client):
                with patch('asyncio.sleep', new_callable=AsyncMock):
                    # Step 1: Connect
                    connect_result = await module.telegram_connect()
                    assert "✅" in connect_result
                    assert "Connesso" in connect_result

                    # Step 2: Count contacts
                    count_result = await module.telegram_count_contacts()
                    assert "2 contatti" in count_result
                    assert len(module.dialogs_cache) == 2

                    # Step 3: Load batch
                    load_result = await module.telegram_load_contacts_batch(0, 2)
                    assert "Caricati contatti 1-2" in load_result
                    assert len(module.contacts_cache) == 2

                    # Step 4: Get all (from cache)
                    contacts_result = await module.telegram_get_all_contacts()
                    assert "2 contatti in cache" in contacts_result

                    # Step 5: Search
                    search_result = await module.telegram_search_contacts("Mario")
                    assert "Mario Rossi" in search_result

    async def test_load_categorize_export_workflow(self, reset_module_state, tmp_path):
        """Test workflow: load contacts -> categorize -> export."""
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

        mock_full_user = MockFullUser(about="")

        async def mock_call(request):
            return mock_full_user
        mock_client.side_effect = mock_call
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch.object(module, 'SCRIPT_DIR', str(tmp_path)):
                with patch('asyncio.sleep', new_callable=AsyncMock):
                    # Step 1: Count and load contacts
                    await module.telegram_count_contacts()
                    await module.telegram_load_contacts_batch(0, 2)
                    assert len(module.contacts_cache) == 2

                    # Step 2: Categorize
                    cat_result = await module.telegram_categorize_contact("Mario", "Founder", "TechCo")
                    assert "✅" in cat_result

                    cat_result2 = await module.telegram_categorize_contact("Luigi", "Developer")
                    assert "✅" in cat_result2

                    # Verify cache updated
                    mario = next(c for c in module.contacts_cache if c['id'] == 1)
                    luigi = next(c for c in module.contacts_cache if c['id'] == 2)
                    assert mario['category'] == "Founder"
                    assert luigi['category'] == "Developer"

                    # Step 3: Export
                    export_result = await module.telegram_export_to_excel("integration_test.xlsx")
                    assert "✅" in export_result
                    assert os.path.exists(tmp_path / "integration_test.xlsx")

    async def test_bulk_categorize_then_get_uncategorized(self, reset_module_state):
        """Test bulk categorize followed by get uncategorized."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        users = [
            MockUser(id=1, first_name="Mario", username="mario"),
            MockUser(id=2, first_name="Luigi", username="luigi"),
            MockUser(id=3, first_name="Anna", username="anna"),
        ]
        dialogs = [MockDialog(is_user=True, entity=u) for u in users]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")

        async def mock_call(request):
            return mock_full_user
        mock_client.side_effect = mock_call
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                # Count and load contacts
                await module.telegram_count_contacts()
                await module.telegram_load_contacts_batch(0, 3)
                assert len(module.contacts_cache) == 3

                # Check all uncategorized
                uncat_result = await module.telegram_get_uncategorized()
                assert "3 contatti da categorizzare" in uncat_result

                # Bulk categorize 2 of 3
                categorizations = json.dumps([
                    {"name": "Mario", "category": "Founder"},
                    {"name": "Luigi", "category": "Developer"},
                ])
                bulk_result = await module.telegram_bulk_categorize(categorizations)
                assert bulk_result.count("✅") == 2

                # Check uncategorized again
                uncat_result = await module.telegram_get_uncategorized()
                assert "1 contatti da categorizzare" in uncat_result
                assert "Anna" in uncat_result
                assert "Mario" not in uncat_result
                assert "Luigi" not in uncat_result


@pytest.mark.asyncio
class TestStateManagement:
    """Tests for global state management."""

    async def test_cache_persistence_across_operations(self, reset_module_state):
        """Test that cache persists across different operations."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=1, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="Original bio")

        async def mock_call(request):
            return mock_full_user
        mock_client.side_effect = mock_call
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                # Load contacts
                await module.telegram_count_contacts()
                await module.telegram_load_contacts_batch(0, 1)

                original_cache = module.contacts_cache.copy()

                # Search (should not modify cache)
                await module.telegram_search_contacts("Mario")
                assert module.contacts_cache == original_cache

                # Categorize (modifies cache)
                await module.telegram_categorize_contact("Mario", "Founder")
                assert module.contacts_cache[0]['category'] == "Founder"

                # Search again (cache should still have category)
                search_result = await module.telegram_search_contacts("Founder")
                assert "Mario" in search_result

    async def test_disconnect_preserves_cache(self, reset_module_state):
        """Test that disconnecting doesn't clear the cache."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True
        mock_client.disconnect = AsyncMock()

        user = MockUser(id=1, first_name="Mario", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")

        async def mock_call(request):
            return mock_full_user
        mock_client.side_effect = mock_call
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                # Load contacts
                await module.telegram_count_contacts()
                await module.telegram_load_contacts_batch(0, 1)
                assert len(module.contacts_cache) == 1

                # Set client for disconnect
                module.client = mock_client

                # Disconnect
                await module.telegram_disconnect()
                assert module.client is None

                # Cache should still exist
                assert len(module.contacts_cache) == 1
                assert module.contacts_cache[0]['first_name'] == "Mario"

    async def test_client_singleton_behavior(self, reset_module_state, mock_env_vars):
        """Test that get_client returns singleton."""
        module = reset_module_state

        with patch.object(module, 'TelegramClient') as mock_tg_client:
            mock_instance = MagicMock()
            mock_tg_client.return_value = mock_instance

            # Multiple calls should return same instance
            client1 = module.get_client()
            client2 = module.get_client()
            client3 = module.get_client()

            assert client1 is client2 is client3
            assert mock_tg_client.call_count == 1

    async def test_dialogs_cache_reused_across_batches(self, reset_module_state):
        """Test that dialogs_cache is reused across batch loads."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        users = [MockUser(id=i, first_name=f"User{i}") for i in range(5)]
        dialogs = [MockDialog(is_user=True, entity=u) for u in users]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                # First count
                await module.telegram_count_contacts()
                assert mock_client.get_dialogs.call_count == 1

                # First batch
                await module.telegram_load_contacts_batch(0, 2)
                # get_dialogs should NOT be called again
                assert mock_client.get_dialogs.call_count == 1

                # Second batch
                await module.telegram_load_contacts_batch(2, 5)
                # get_dialogs should still NOT be called again
                assert mock_client.get_dialogs.call_count == 1


@pytest.mark.asyncio
class TestErrorRecovery:
    """Tests for error recovery scenarios."""

    async def test_cache_operations_without_prior_fetch(self, reset_module_state):
        """Test cache-dependent operations when cache is empty."""
        module = reset_module_state
        module.contacts_cache = []

        # All cache-dependent operations should fail gracefully
        search_result = await module.telegram_search_contacts("test")
        assert "❌" in search_result
        assert "Nessun contatto in cache" in search_result

        cat_result = await module.telegram_categorize_contact("test", "category")
        assert "❌" in cat_result

        bulk_result = await module.telegram_bulk_categorize('[]')
        assert "" == bulk_result or "❌" in bulk_result

        uncat_result = await module.telegram_get_uncategorized()
        assert "❌" in uncat_result

        export_result = await module.telegram_export_to_excel()
        assert "❌" in export_result

        get_all_result = await module.telegram_get_all_contacts()
        assert "❌" in get_all_result

    async def test_auto_connect_in_count_contacts(self, reset_module_state):
        """Test that telegram_count_contacts auto-connects."""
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

    async def test_auto_connect_in_load_batch(self, reset_module_state):
        """Test that telegram_load_contacts_batch auto-connects."""
        module = reset_module_state

        mock_client = AsyncMock()
        # is_connected() is called synchronously, so use MagicMock for it
        mock_client.is_connected = MagicMock(return_value=False)
        mock_client.connect = AsyncMock()

        # Need at least one dialog to avoid division by zero
        user = MockUser(id=1, first_name="Mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="")
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                result = await module.telegram_load_contacts_batch(0, 1)

                mock_client.connect.assert_called_once()


@pytest.mark.asyncio
class TestDataConsistency:
    """Tests for data consistency."""

    async def test_contact_data_structure_integrity(self, reset_module_state):
        """Test that contact data structure is consistent."""
        module = reset_module_state

        mock_client = AsyncMock()
        mock_client.is_connected.return_value = True

        user = MockUser(id=123, first_name="Mario", last_name="Rossi", username="mario")
        dialogs = [MockDialog(is_user=True, entity=user)]
        mock_client.get_dialogs = AsyncMock(return_value=dialogs)

        mock_full_user = MockFullUser(about="Test bio")

        async def mock_call(request):
            return mock_full_user
        mock_client.side_effect = mock_call
        mock_client.return_value = mock_full_user

        mock_msg = MockMessage(text="Test", date=datetime(2024, 1, 15))
        mock_client.iter_messages = MagicMock(return_value=MockAsyncIterator([mock_msg]))

        with patch.object(module, 'get_client', return_value=mock_client):
            with patch('asyncio.sleep', new_callable=AsyncMock):
                await module.telegram_count_contacts()
                await module.telegram_load_contacts_batch(0, 1)

                contact = module.contacts_cache[0]

                # Verify all required fields exist
                required_fields = [
                    'id', 'first_name', 'last_name', 'username',
                    'bio', 'last_message_date', 'category',
                    'company_protocol', 'notes'
                ]
                for field in required_fields:
                    assert field in contact, f"Missing field: {field}"

                # Verify types
                assert isinstance(contact['id'], int)
                assert isinstance(contact['first_name'], str)
                assert isinstance(contact['last_name'], str)
                assert isinstance(contact['username'], str)
                assert isinstance(contact['bio'], str)
                assert isinstance(contact['last_message_date'], str)
                assert isinstance(contact['category'], str)
                assert isinstance(contact['company_protocol'], str)
                assert isinstance(contact['notes'], str)

    async def test_categorization_updates_correct_fields(self, reset_module_state, sample_contacts_cache):
        """Test that categorization only updates intended fields."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        # Get original contact data
        original_luigi = {k: v for k, v in module.contacts_cache[1].items()}

        await module.telegram_categorize_contact("Luigi", "NewCategory", "NewCompany", "NewNotes")

        luigi = module.contacts_cache[1]

        # Only these fields should change
        assert luigi['category'] == "NewCategory"
        assert luigi['company_protocol'] == "NewCompany"
        assert luigi['notes'] == "NewNotes"

        # These fields should NOT change
        assert luigi['id'] == original_luigi['id']
        assert luigi['first_name'] == original_luigi['first_name']
        assert luigi['last_name'] == original_luigi['last_name']
        assert luigi['username'] == original_luigi['username']
        assert luigi['bio'] == original_luigi['bio']
        assert luigi['last_message_date'] == original_luigi['last_message_date']
