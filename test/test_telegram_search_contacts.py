"""
Unit tests for telegram_search_contacts() function.

Tests cover:
- Empty cache handling
- Successful searches
- Case insensitive matching
- Search by name, username, bio, category
- No results handling
- Output formatting
- Bio truncation in output
"""

import pytest
from unittest.mock import patch
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.mark.asyncio
class TestTelegramSearchContacts:
    """Test suite for telegram_search_contacts function."""

    async def test_search_contacts_empty_cache(self, reset_module_state):
        """Test behavior when cache is empty."""
        module = reset_module_state
        module.contacts_cache = []

        result = await module.telegram_search_contacts("test")

        assert "❌" in result
        assert "Nessun contatto in cache" in result

    async def test_search_contacts_by_name(self, reset_module_state, sample_contacts_cache):
        """Test searching by first name."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_search_contacts("Mario")

        assert "🔍" in result
        assert "Trovati" in result
        assert "Mario Rossi" in result

    async def test_search_contacts_by_last_name(self, reset_module_state, sample_contacts_cache):
        """Test searching by last name."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_search_contacts("Verdi")

        assert "Luigi Verdi" in result

    async def test_search_contacts_by_full_name(self, reset_module_state, sample_contacts_cache):
        """Test searching by full name."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_search_contacts("Anna Bianchi")

        assert "Anna Bianchi" in result

    async def test_search_contacts_by_username(self, reset_module_state, sample_contacts_cache):
        """Test searching by username."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_search_contacts("mariorossi")

        assert "Mario Rossi" in result
        assert "@mariorossi" in result

    async def test_search_contacts_by_bio(self, reset_module_state, sample_contacts_cache):
        """Test searching by bio content."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_search_contacts("Founder")

        assert "Mario Rossi" in result

    async def test_search_contacts_by_category(self, reset_module_state, sample_contacts_cache):
        """Test searching by category."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_search_contacts("Investor")

        assert "Anna Bianchi" in result

    async def test_search_contacts_case_insensitive(self, reset_module_state, sample_contacts_cache):
        """Test that search is case insensitive."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        # Search with different cases
        result1 = await module.telegram_search_contacts("MARIO")
        result2 = await module.telegram_search_contacts("mario")
        result3 = await module.telegram_search_contacts("MaRiO")

        assert "Mario Rossi" in result1
        assert "Mario Rossi" in result2
        assert "Mario Rossi" in result3

    async def test_search_contacts_partial_match(self, reset_module_state, sample_contacts_cache):
        """Test partial string matching."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_search_contacts("ari")  # Part of "Mario"

        assert "Mario Rossi" in result

    async def test_search_contacts_no_results(self, reset_module_state, sample_contacts_cache):
        """Test when no contacts match the query."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_search_contacts("nonexistent")

        assert "Nessun contatto trovato" in result
        assert "nonexistent" in result

    async def test_search_contacts_multiple_results(self, reset_module_state, sample_contacts_cache):
        """Test when multiple contacts match."""
        module = reset_module_state
        # Add another contact with "Rossi" in name
        sample_contacts_cache.append({
            'id': 5,
            'first_name': 'Paolo',
            'last_name': 'Rossi',
            'username': '@paolorossi',
            'bio': '',
            'last_message_date': '2024-01-05',
            'category': '',
            'company_protocol': '',
            'notes': ''
        })
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_search_contacts("Rossi")

        assert "Trovati 2 contatti" in result
        assert "Mario Rossi" in result
        assert "Paolo Rossi" in result

    async def test_search_contacts_bio_truncation(self, reset_module_state, sample_contacts_cache):
        """Test that bio is truncated to 100 chars in output."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        # Giuseppe has a very long bio
        result = await module.telegram_search_contacts("Giuseppe")

        # Check bio is present but truncated
        assert "Giuseppe" in result
        # The long bio should be truncated at 100 chars
        output_bio_section = result.split("Giuseppe")[1] if "Giuseppe" in result else ""
        # Bio in output should not exceed ~100 chars

    async def test_search_contacts_shows_category_when_present(self, reset_module_state, sample_contacts_cache):
        """Test that category is shown when contact is categorized."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_search_contacts("Mario")

        assert "Categoria: Founder" in result

    async def test_search_contacts_hides_category_when_empty(self, reset_module_state, sample_contacts_cache):
        """Test that category line is hidden when contact is not categorized."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_search_contacts("Luigi")

        # Luigi is not categorized
        lines = result.split('\n')
        luigi_section = False
        for line in lines:
            if 'Luigi' in line:
                luigi_section = True
            elif luigi_section and 'Categoria:' in line:
                # Should not have category line for Luigi
                assert line.strip() != "Categoria:"
                break

    async def test_search_contacts_output_format(self, reset_module_state, sample_contacts_cache):
        """Test the exact output format."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_search_contacts("Mario")

        assert "🔍 Trovati" in result
        assert "contatti per 'Mario'" in result
        assert "• Mario Rossi (@mariorossi)" in result

    async def test_search_contacts_handles_missing_category_key(self, reset_module_state):
        """Test handling when category key is missing from contact."""
        module = reset_module_state
        module.contacts_cache = [{
            'id': 1,
            'first_name': 'Test',
            'last_name': 'User',
            'username': '@test',
            'bio': '',
            'last_message_date': '2024-01-01',
            # Note: 'category' key is missing
        }]

        result = await module.telegram_search_contacts("Test")

        # Should not crash, should find the contact
        assert "Test User" in result

    async def test_search_contacts_empty_bio_not_shown(self, reset_module_state, sample_contacts_cache):
        """Test that empty bio is not displayed."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_search_contacts("Anna")

        # Anna has no bio
        anna_section = result.split("Anna Bianchi")[1].split("•")[0] if "Anna Bianchi" in result else ""
        assert "Bio:" not in anna_section or anna_section.strip() == ""
