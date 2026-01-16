"""
Unit tests for telegram_bulk_categorize() function.

Tests cover:
- Empty cache handling
- Invalid JSON handling
- Successful bulk categorization
- Partial success (some found, some not)
- Default values for missing fields
- First match behavior
- Results formatting
"""

import pytest
import json
from unittest.mock import patch
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.mark.asyncio
class TestTelegramBulkCategorize:
    """Test suite for telegram_bulk_categorize function."""

    async def test_bulk_categorize_empty_cache(self, reset_module_state):
        """Test behavior when cache is empty."""
        module = reset_module_state
        module.contacts_cache = []

        categorizations = json.dumps([{"name": "Test", "category": "Dev"}])
        result = await module.telegram_bulk_categorize(categorizations)

        assert "❌" in result
        assert "Nessun contatto in cache" in result

    async def test_bulk_categorize_invalid_json(self, reset_module_state, sample_contacts_cache):
        """Test handling of invalid JSON."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_bulk_categorize("not valid json")

        assert "❌" in result
        assert "JSON non valido" in result

    async def test_bulk_categorize_malformed_json(self, reset_module_state, sample_contacts_cache):
        """Test handling of malformed JSON (missing brackets, etc)."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_bulk_categorize('{"name": "test"')  # Missing closing

        assert "❌" in result
        assert "JSON non valido" in result

    async def test_bulk_categorize_success_single_item(self, reset_module_state, sample_contacts_cache):
        """Test successful categorization of a single contact."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([
            {"name": "Luigi", "category": "Developer", "company": "TechCo", "notes": "Test"}
        ])
        result = await module.telegram_bulk_categorize(categorizations)

        assert "✅" in result
        assert "Luigi" in result
        assert "Developer" in result

        # Verify cache
        luigi = next(c for c in module.contacts_cache if c['id'] == 2)
        assert luigi['category'] == "Developer"
        assert luigi['company_protocol'] == "TechCo"
        assert luigi['notes'] == "Test"

    async def test_bulk_categorize_success_multiple_items(self, reset_module_state, sample_contacts_cache):
        """Test successful categorization of multiple contacts."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([
            {"name": "Luigi", "category": "Developer"},
            {"name": "Giuseppe", "category": "Designer"},
        ])
        result = await module.telegram_bulk_categorize(categorizations)

        assert result.count("✅") == 2
        assert "Luigi" in result
        assert "Giuseppe" in result

        # Verify cache
        luigi = next(c for c in module.contacts_cache if c['id'] == 2)
        giuseppe = next(c for c in module.contacts_cache if c['id'] == 4)
        assert luigi['category'] == "Developer"
        assert giuseppe['category'] == "Designer"

    async def test_bulk_categorize_partial_success(self, reset_module_state, sample_contacts_cache):
        """Test when some contacts are found and some are not."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([
            {"name": "Luigi", "category": "Developer"},
            {"name": "Nonexistent", "category": "Unknown"},
        ])
        result = await module.telegram_bulk_categorize(categorizations)

        assert "✅" in result
        assert "❌" in result
        assert "Luigi" in result
        assert "Nonexistent" in result
        assert "non trovato" in result

    async def test_bulk_categorize_all_not_found(self, reset_module_state, sample_contacts_cache):
        """Test when no contacts are found."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([
            {"name": "Unknown1", "category": "Cat1"},
            {"name": "Unknown2", "category": "Cat2"},
        ])
        result = await module.telegram_bulk_categorize(categorizations)

        assert result.count("❌") == 2
        assert "non trovato" in result

    async def test_bulk_categorize_default_category(self, reset_module_state, sample_contacts_cache):
        """Test default category value when not provided."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([
            {"name": "Luigi"}  # No category provided
        ])
        result = await module.telegram_bulk_categorize(categorizations)

        # Should use '' (empty string) as default - uncategorized contacts are excluded from export
        luigi = next(c for c in module.contacts_cache if c['id'] == 2)
        assert luigi['category'] == ""

    async def test_bulk_categorize_empty_company_notes(self, reset_module_state, sample_contacts_cache):
        """Test default empty values for company and notes."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([
            {"name": "Luigi", "category": "Developer"}
            # No company or notes provided
        ])
        result = await module.telegram_bulk_categorize(categorizations)

        luigi = next(c for c in module.contacts_cache if c['id'] == 2)
        assert luigi['company_protocol'] == ""
        assert luigi['notes'] == ""

    async def test_bulk_categorize_case_insensitive(self, reset_module_state, sample_contacts_cache):
        """Test case insensitive name matching."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([
            {"name": "LUIGI", "category": "Developer"}
        ])
        result = await module.telegram_bulk_categorize(categorizations)

        assert "✅" in result
        assert "Luigi" in result

    async def test_bulk_categorize_strips_at_symbol(self, reset_module_state, sample_contacts_cache):
        """Test that @ symbol is stripped from names."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([
            {"name": "@luigiverdi", "category": "Developer"}
        ])
        result = await module.telegram_bulk_categorize(categorizations)

        assert "✅" in result

    async def test_bulk_categorize_partial_name_match(self, reset_module_state, sample_contacts_cache):
        """Test partial name matching."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([
            {"name": "luigi", "category": "Partial"}
        ])
        result = await module.telegram_bulk_categorize(categorizations)

        assert "✅" in result

        luigi = next(c for c in module.contacts_cache if c['id'] == 2)
        assert luigi['category'] == "Partial"

    async def test_bulk_categorize_first_match_only(self, reset_module_state, sample_contacts_cache):
        """Test that only first matching contact is categorized."""
        module = reset_module_state
        # Add another Mario
        sample_contacts_cache.append({
            'id': 5,
            'first_name': 'Mario',
            'last_name': 'Bianchi',
            'username': '@mariob',
            'bio': '',
            'last_message_date': '2024-01-05',
            'category': '',
            'company_protocol': '',
            'notes': ''
        })
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([
            {"name": "Mario", "category": "FirstOnly"}
        ])
        result = await module.telegram_bulk_categorize(categorizations)

        # Only first Mario should be categorized
        mario_rossi = next(c for c in module.contacts_cache if c['id'] == 1)
        mario_bianchi = next(c for c in module.contacts_cache if c['id'] == 5)

        assert mario_rossi['category'] == "FirstOnly"
        assert mario_bianchi['category'] == ""

    async def test_bulk_categorize_empty_array(self, reset_module_state, sample_contacts_cache):
        """Test with empty JSON array."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([])
        result = await module.telegram_bulk_categorize(categorizations)

        # Should return empty results
        assert result == ""

    async def test_bulk_categorize_missing_name_field(self, reset_module_state, sample_contacts_cache):
        """Test handling when name field is missing.

        Note: Empty string ('') matches any name due to 'in' operator behavior,
        so the first contact in cache will be matched.
        """
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([
            {"category": "Developer"}  # No name - will use empty string
        ])
        result = await module.telegram_bulk_categorize(categorizations)

        # Empty string matches first contact due to 'in' operator behavior
        # '' in 'mario rossi' == True
        assert "✅" in result  # First contact gets categorized

    async def test_bulk_categorize_results_order(self, reset_module_state, sample_contacts_cache):
        """Test that results are returned in same order as input."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([
            {"name": "Luigi", "category": "First"},
            {"name": "Mario", "category": "Second"},
            {"name": "Anna", "category": "Third"},
        ])
        result = await module.telegram_bulk_categorize(categorizations)

        lines = result.strip().split('\n')
        assert "Luigi" in lines[0]
        assert "Mario" in lines[1]
        assert "Anna" in lines[2]


@pytest.mark.asyncio
class TestTelegramBulkCategorizeReturnFormat:
    """Test return message formats for telegram_bulk_categorize."""

    async def test_success_line_format(self, reset_module_state, sample_contacts_cache):
        """Test format of success lines."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([
            {"name": "Luigi", "category": "Developer"}
        ])
        result = await module.telegram_bulk_categorize(categorizations)

        # Format: ✅ FirstName → Category
        assert "✅ Luigi → Developer" in result

    async def test_failure_line_format(self, reset_module_state, sample_contacts_cache):
        """Test format of failure lines."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        categorizations = json.dumps([
            {"name": "Unknown", "category": "Cat"}
        ])
        result = await module.telegram_bulk_categorize(categorizations)

        assert "❌ Unknown non trovato" in result
