"""
Unit tests for telegram_categorize_contact() function.

Tests cover:
- Empty cache handling
- Successful categorization
- Contact not found handling
- Search by username
- Search by name
- Case insensitive search
- Partial matching
- Optional parameters (company_protocol, notes)
- Cache modification verification
"""

import pytest
from unittest.mock import patch
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.mark.asyncio
class TestTelegramCategorizeContact:
    """Test suite for telegram_categorize_contact function."""

    async def test_categorize_contact_empty_cache(self, reset_module_state):
        """Test behavior when cache is empty."""
        module = reset_module_state
        module.contacts_cache = []

        result = await module.telegram_categorize_contact("test", "Developer")

        assert "❌" in result
        assert "Nessun contatto in cache" in result

    async def test_categorize_contact_success_by_username(self, reset_module_state, sample_contacts_cache):
        """Test successful categorization by username."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact("@luigiverdi", "Developer")

        assert "✅" in result
        assert "Luigi Verdi" in result
        assert "Developer" in result

        # Verify cache was updated
        luigi = next(c for c in module.contacts_cache if c['id'] == 2)
        assert luigi['category'] == "Developer"

    async def test_categorize_contact_success_by_name(self, reset_module_state, sample_contacts_cache):
        """Test successful categorization by name."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact("Luigi Verdi", "Consultant")

        assert "✅" in result
        assert "Luigi Verdi" in result
        assert "Consultant" in result

    async def test_categorize_contact_not_found(self, reset_module_state, sample_contacts_cache):
        """Test when contact is not found."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact("nonexistent", "Category")

        assert "❌" in result
        assert "Contatto" in result
        assert "non trovato" in result
        assert "nonexistent" in result

    async def test_categorize_contact_case_insensitive(self, reset_module_state, sample_contacts_cache):
        """Test case insensitive search."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact("LUIGI", "TestCategory")

        assert "✅" in result
        assert "Luigi Verdi" in result

    async def test_categorize_contact_strips_at_symbol(self, reset_module_state, sample_contacts_cache):
        """Test that @ symbol is stripped from username."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact("@luigiverdi", "Manager")

        assert "✅" in result
        assert "Luigi" in result

    async def test_categorize_contact_partial_match(self, reset_module_state, sample_contacts_cache):
        """Test partial matching of names."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact("luigi", "PartialMatch")

        assert "✅" in result
        assert "Luigi" in result

    async def test_categorize_contact_with_company_protocol(self, reset_module_state, sample_contacts_cache):
        """Test categorization with company_protocol parameter."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact(
            "Luigi",
            "Developer",
            company_protocol="TechStartup"
        )

        assert "✅" in result
        assert "TechStartup" in result

        # Verify cache
        luigi = next(c for c in module.contacts_cache if c['id'] == 2)
        assert luigi['company_protocol'] == "TechStartup"

    async def test_categorize_contact_with_notes(self, reset_module_state, sample_contacts_cache):
        """Test categorization with notes parameter."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact(
            "Luigi",
            "Developer",
            notes="Great developer, met at conference"
        )

        assert "✅" in result
        assert "Note:" in result
        assert "Great developer" in result

        # Verify cache
        luigi = next(c for c in module.contacts_cache if c['id'] == 2)
        assert luigi['notes'] == "Great developer, met at conference"

    async def test_categorize_contact_with_all_params(self, reset_module_state, sample_contacts_cache):
        """Test categorization with all parameters."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact(
            "Luigi",
            "Founder",
            company_protocol="StartupXYZ",
            notes="Potential partner"
        )

        assert "✅" in result
        assert "Founder" in result
        assert "StartupXYZ" in result
        assert "Potential partner" in result

        # Verify all fields in cache
        luigi = next(c for c in module.contacts_cache if c['id'] == 2)
        assert luigi['category'] == "Founder"
        assert luigi['company_protocol'] == "StartupXYZ"
        assert luigi['notes'] == "Potential partner"

    async def test_categorize_contact_overwrites_existing(self, reset_module_state, sample_contacts_cache):
        """Test that re-categorizing overwrites previous values."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        # Mario already has category "Founder"
        mario = next(c for c in module.contacts_cache if c['id'] == 1)
        assert mario['category'] == "Founder"

        result = await module.telegram_categorize_contact("Mario", "Investor")

        assert "✅" in result
        assert "Investor" in result

        # Verify cache was updated
        mario = next(c for c in module.contacts_cache if c['id'] == 1)
        assert mario['category'] == "Investor"

    async def test_categorize_contact_empty_category(self, reset_module_state, sample_contacts_cache):
        """Test categorization with empty category string."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact("Luigi", "")

        # Should still succeed (no validation)
        assert "✅" in result

        luigi = next(c for c in module.contacts_cache if c['id'] == 2)
        assert luigi['category'] == ""

    async def test_categorize_contact_first_match_only(self, reset_module_state, sample_contacts_cache):
        """Test that only the first matching contact is categorized."""
        module = reset_module_state
        # Add another contact with similar name
        sample_contacts_cache.append({
            'id': 5,
            'first_name': 'Mario',
            'last_name': 'Bianchi',
            'username': '@mariobianchi',
            'bio': '',
            'last_message_date': '2024-01-05',
            'category': '',
            'company_protocol': '',
            'notes': ''
        })
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact("Mario", "FirstMatchTest")

        # First Mario (Rossi) should be updated, not the second
        mario_rossi = next(c for c in module.contacts_cache if c['id'] == 1)
        mario_bianchi = next(c for c in module.contacts_cache if c['id'] == 5)

        # Note: The function uses 'in' operator, so first match in iteration wins
        # Mario Rossi is first in the list
        assert mario_rossi['category'] == "FirstMatchTest"
        assert mario_bianchi['category'] == ""  # Not updated


@pytest.mark.asyncio
class TestTelegramCategorizeContactReturnFormat:
    """Test return message formats for telegram_categorize_contact."""

    async def test_success_message_basic(self, reset_module_state, sample_contacts_cache):
        """Test basic success message format."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact("Luigi", "Developer")

        assert result.startswith("✅")
        assert "categorizzato come: Developer" in result

    async def test_success_message_with_company(self, reset_module_state, sample_contacts_cache):
        """Test success message with company."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact("Luigi", "Dev", company_protocol="Corp")

        assert "| Corp" in result

    async def test_success_message_with_notes(self, reset_module_state, sample_contacts_cache):
        """Test success message with notes."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact("Luigi", "Dev", notes="Test note")

        assert "| Note: Test note" in result

    async def test_error_message_format(self, reset_module_state, sample_contacts_cache):
        """Test error message format."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        result = await module.telegram_categorize_contact("nonexistent", "Category")

        assert result == "❌ Contatto 'nonexistent' non trovato"
