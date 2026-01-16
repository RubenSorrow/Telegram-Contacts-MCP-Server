"""
Unit tests for telegram_get_uncategorized() function.

Tests cover:
- Empty cache handling
- All contacts categorized scenario
- Some uncategorized contacts
- Output formatting
- Bio truncation
- Handling of missing category key
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.mark.asyncio
class TestTelegramGetUncategorized:
    """Test suite for telegram_get_uncategorized function."""

    async def test_get_uncategorized_empty_cache(self, reset_module_state):
        """Test behavior when cache is empty."""
        module = reset_module_state
        module.contacts_cache = []

        result = await module.telegram_get_uncategorized()

        assert "❌" in result
        assert "Nessun contatto in cache" in result

    async def test_get_uncategorized_all_categorized(self, reset_module_state):
        """Test when all contacts are already categorized."""
        module = reset_module_state
        module.contacts_cache = [
            {
                'id': 1,
                'first_name': 'Mario',
                'last_name': 'Rossi',
                'username': '@mario',
                'bio': '',
                'last_message_date': '2024-01-15',
                'category': 'Developer',
                'company_protocol': '',
                'notes': ''
            },
            {
                'id': 2,
                'first_name': 'Luigi',
                'last_name': 'Verdi',
                'username': '@luigi',
                'bio': '',
                'last_message_date': '2024-01-10',
                'category': 'Designer',
                'company_protocol': '',
                'notes': ''
            }
        ]

        result = await module.telegram_get_uncategorized()

        assert "✅" in result
        assert "Tutti i contatti sono stati categorizzati" in result

    async def test_get_uncategorized_some_uncategorized(self, reset_module_state, sample_contacts_cache):
        """Test when some contacts are uncategorized."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_get_uncategorized()

        assert "📋" in result
        assert "contatti da categorizzare" in result
        # Luigi and Giuseppe are uncategorized in sample_contacts_cache
        assert "Luigi Verdi" in result
        assert "Giuseppe" in result
        # Mario and Anna are categorized
        assert "Mario Rossi" not in result
        assert "Anna Bianchi" not in result

    async def test_get_uncategorized_count(self, reset_module_state, sample_contacts_cache):
        """Test that uncategorized count is correct."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_get_uncategorized()

        # Count uncategorized in sample_contacts_cache
        uncategorized_count = sum(1 for c in sample_contacts_cache if not c.get('category'))
        assert f"{uncategorized_count} contatti da categorizzare" in result

    async def test_get_uncategorized_shows_username(self, reset_module_state, sample_contacts_cache):
        """Test that usernames are displayed."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_get_uncategorized()

        assert "@luigiverdi" in result
        assert "@giuseppe" in result

    async def test_get_uncategorized_shows_last_message_date(self, reset_module_state, sample_contacts_cache):
        """Test that last message dates are shown."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_get_uncategorized()

        assert "Ultimo msg:" in result

    async def test_get_uncategorized_bio_truncation(self, reset_module_state, sample_contacts_cache):
        """Test that bio is truncated to 150 characters."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_get_uncategorized()

        # Giuseppe has a very long bio
        # The bio in output should be truncated to 150 chars
        lines_with_bio = [line for line in result.split('\n') if 'Bio:' in line]
        for line in lines_with_bio:
            bio_content = line.split('Bio:')[1].strip()
            # Bio should not exceed 150 chars (plus potential ellipsis)
            assert len(bio_content) <= 155  # Allow some margin for formatting

    async def test_get_uncategorized_empty_category_treated_as_uncategorized(self, reset_module_state):
        """Test that empty category string is treated as uncategorized."""
        module = reset_module_state
        module.contacts_cache = [{
            'id': 1,
            'first_name': 'Test',
            'last_name': 'User',
            'username': '@test',
            'bio': '',
            'last_message_date': '2024-01-15',
            'category': '',  # Empty string
            'company_protocol': '',
            'notes': ''
        }]

        result = await module.telegram_get_uncategorized()

        assert "Test User" in result
        assert "1 contatti da categorizzare" in result

    async def test_get_uncategorized_missing_category_key(self, reset_module_state):
        """Test handling when category key is missing entirely."""
        module = reset_module_state
        module.contacts_cache = [{
            'id': 1,
            'first_name': 'Test',
            'last_name': 'User',
            'username': '@test',
            'bio': '',
            'last_message_date': '2024-01-15',
            # No 'category' key at all
        }]

        result = await module.telegram_get_uncategorized()

        # Should treat missing key as uncategorized (using .get())
        assert "Test User" in result

    async def test_get_uncategorized_numbered_list(self, reset_module_state, sample_contacts_cache):
        """Test that output is a numbered list."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_get_uncategorized()

        # Should have numbered entries
        assert "1." in result
        assert "2." in result

    async def test_get_uncategorized_bio_shown_when_present(self, reset_module_state, sample_contacts_cache):
        """Test that bio is shown when present."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_get_uncategorized()

        # Giuseppe has a bio (long one)
        assert "Bio:" in result

    async def test_get_uncategorized_bio_hidden_when_empty(self, reset_module_state):
        """Test that bio line is not shown when bio is empty."""
        module = reset_module_state
        module.contacts_cache = [{
            'id': 1,
            'first_name': 'Test',
            'last_name': 'User',
            'username': '@test',
            'bio': '',  # Empty bio
            'last_message_date': '2024-01-15',
            'category': '',
        }]

        result = await module.telegram_get_uncategorized()

        # Count Bio: occurrences - should not appear for this contact
        assert "Test User" in result
        # The contact section shouldn't have Bio: line
        lines = result.split('\n')
        test_user_idx = next(i for i, line in enumerate(lines) if 'Test User' in line)
        # Check next few lines for Bio:
        section_lines = lines[test_user_idx:test_user_idx + 4]
        bio_lines = [l for l in section_lines if 'Bio:' in l]
        assert len(bio_lines) == 0 or all('Bio: ' in l and l.split('Bio:')[1].strip() == '' for l in bio_lines)


@pytest.mark.asyncio
class TestTelegramGetUncategorizedOutputFormat:
    """Test output format for telegram_get_uncategorized."""

    async def test_header_format(self, reset_module_state, sample_contacts_cache):
        """Test header format."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_get_uncategorized()

        # Header should include emoji and count
        first_line = result.split('\n')[0]
        assert "📋" in first_line
        assert "contatti da categorizzare" in first_line

    async def test_contact_entry_format(self, reset_module_state):
        """Test individual contact entry format."""
        module = reset_module_state
        module.contacts_cache = [{
            'id': 1,
            'first_name': 'Mario',
            'last_name': 'Rossi',
            'username': '@mariorossi',
            'bio': 'Test bio content',
            'last_message_date': '2024-01-15',
            'category': '',
        }]

        result = await module.telegram_get_uncategorized()

        assert "1. Mario Rossi (@mariorossi)" in result
        assert "Bio: Test bio content" in result
        assert "Ultimo msg: 2024-01-15" in result

    async def test_all_categorized_message(self, reset_module_state):
        """Test success message when all are categorized."""
        module = reset_module_state
        module.contacts_cache = [{
            'id': 1,
            'first_name': 'Test',
            'last_name': 'User',
            'username': '@test',
            'bio': '',
            'last_message_date': '2024-01-15',
            'category': 'Developer',
        }]

        result = await module.telegram_get_uncategorized()

        assert result == "✅ Tutti i contatti sono stati categorizzati!"
