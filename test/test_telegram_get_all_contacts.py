"""
Unit tests for telegram_get_all_contacts() function.

Tests cover:
- Empty cache handling
- Cache with contacts - output formatting
- Multiple contacts display
- Bio display and truncation
- Last message date display
- Contact numbering

Note: telegram_get_all_contacts() now only reads from cache.
Contact fetching is done by telegram_count_contacts() and telegram_load_contacts_batch().
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.mark.asyncio
class TestTelegramGetAllContacts:
    """Test suite for telegram_get_all_contacts function."""

    async def test_get_all_contacts_empty_cache(self, reset_module_state):
        """Test behavior when cache is empty."""
        module = reset_module_state
        module.contacts_cache = []

        result = await module.telegram_get_all_contacts()

        assert "❌" in result
        assert "Nessun contatto in cache" in result

    async def test_get_all_contacts_with_cache(self, reset_module_state, sample_contacts_cache):
        """Test successful retrieval of contacts from cache."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_get_all_contacts()

        assert "📱" in result
        assert "4 contatti in cache" in result
        assert "Mario Rossi" in result
        assert "@mariorossi" in result

    async def test_get_all_contacts_shows_bio(self, reset_module_state):
        """Test that bio is displayed when present."""
        module = reset_module_state
        module.contacts_cache = [
            {
                'id': 1,
                'first_name': 'Mario',
                'last_name': 'Rossi',
                'username': '@mario',
                'bio': 'Founder at TechCorp',
                'last_message_date': '2024-01-15',
                'category': '',
                'company_protocol': '',
                'notes': ''
            }
        ]

        result = await module.telegram_get_all_contacts()

        assert "Bio: Founder at TechCorp" in result

    async def test_get_all_contacts_truncates_long_bio(self, reset_module_state):
        """Test that long bios are truncated in display."""
        module = reset_module_state
        long_bio = "A" * 200
        module.contacts_cache = [
            {
                'id': 1,
                'first_name': 'Mario',
                'last_name': 'Rossi',
                'username': '@mario',
                'bio': long_bio,
                'last_message_date': '2024-01-15',
                'category': '',
                'company_protocol': '',
                'notes': ''
            }
        ]

        result = await module.telegram_get_all_contacts()

        # Bio should be truncated to 100 chars + "..."
        assert "Bio: " + "A" * 100 + "..." in result

    async def test_get_all_contacts_no_bio_display_when_empty(self, reset_module_state):
        """Test that bio line is not shown when bio is empty."""
        module = reset_module_state
        module.contacts_cache = [
            {
                'id': 1,
                'first_name': 'Mario',
                'last_name': 'Rossi',
                'username': '@mario',
                'bio': '',
                'last_message_date': '2024-01-15',
                'category': '',
                'company_protocol': '',
                'notes': ''
            }
        ]

        result = await module.telegram_get_all_contacts()

        # Should not have "Bio:" line
        assert "Bio:" not in result
        assert "Mario Rossi" in result

    async def test_get_all_contacts_shows_last_message_date(self, reset_module_state):
        """Test that last message date is displayed."""
        module = reset_module_state
        module.contacts_cache = [
            {
                'id': 1,
                'first_name': 'Mario',
                'last_name': 'Rossi',
                'username': '@mario',
                'bio': '',
                'last_message_date': '2024-01-15',
                'category': '',
                'company_protocol': '',
                'notes': ''
            }
        ]

        result = await module.telegram_get_all_contacts()

        assert "Ultimo msg: 2024-01-15" in result

    async def test_get_all_contacts_shows_na_for_no_date(self, reset_module_state):
        """Test that N/A is shown when no date available."""
        module = reset_module_state
        module.contacts_cache = [
            {
                'id': 1,
                'first_name': 'Anna',
                'last_name': 'Bianchi',
                'username': 'N/A',
                'bio': '',
                'last_message_date': 'N/A',
                'category': '',
                'company_protocol': '',
                'notes': ''
            }
        ]

        result = await module.telegram_get_all_contacts()

        assert "Ultimo msg: N/A" in result

    async def test_get_all_contacts_numbering(self, reset_module_state, sample_contacts_cache):
        """Test that contacts are numbered correctly."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_get_all_contacts()

        assert "1. Mario Rossi" in result
        assert "2. Luigi Verdi" in result
        assert "3. Anna Bianchi" in result
        assert "4. Giuseppe" in result

    async def test_get_all_contacts_handles_missing_last_name(self, reset_module_state):
        """Test handling of contacts without last name."""
        module = reset_module_state
        module.contacts_cache = [
            {
                'id': 1,
                'first_name': 'Giuseppe',
                'last_name': '',
                'username': '@giuseppe',
                'bio': '',
                'last_message_date': '2024-01-15',
                'category': '',
                'company_protocol': '',
                'notes': ''
            }
        ]

        result = await module.telegram_get_all_contacts()

        # Name should just be first name without trailing space
        assert "1. Giuseppe (@giuseppe)" in result

    async def test_get_all_contacts_output_format(self, reset_module_state):
        """Test the exact output format."""
        module = reset_module_state
        module.contacts_cache = [
            {
                'id': 1,
                'first_name': 'Mario',
                'last_name': 'Rossi',
                'username': '@mario',
                'bio': 'Short bio',
                'last_message_date': '2024-01-15',
                'category': '',
                'company_protocol': '',
                'notes': ''
            }
        ]

        result = await module.telegram_get_all_contacts()

        assert "📱 1 contatti in cache:" in result
        assert "1. Mario Rossi (@mario)" in result
        assert "Bio: Short bio..." in result
        assert "Ultimo msg: 2024-01-15" in result

    async def test_get_all_contacts_single_contact(self, reset_module_state):
        """Test with single contact in cache."""
        module = reset_module_state
        module.contacts_cache = [
            {
                'id': 1,
                'first_name': 'Solo',
                'last_name': 'User',
                'username': '@solo',
                'bio': '',
                'last_message_date': '2024-01-01',
                'category': '',
                'company_protocol': '',
                'notes': ''
            }
        ]

        result = await module.telegram_get_all_contacts()

        assert "1 contatti in cache" in result
        assert "Solo User" in result
