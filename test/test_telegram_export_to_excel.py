"""
Unit tests for telegram_export_to_excel() function.

Tests cover:
- Empty cache handling
- Default filename generation
- Custom filename handling
- .xlsx extension handling
- Excel file creation
- Data structure verification
- Sorting behavior
- Statistics generation

Note: The function now uses SCRIPT_DIR for filepath, so we patch that instead of chdir.
"""

import pytest
import os
from datetime import datetime
from unittest.mock import patch, MagicMock
import pandas as pd
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.mark.asyncio
class TestTelegramExportToExcel:
    """Test suite for telegram_export_to_excel function."""

    async def test_export_empty_cache(self, reset_module_state):
        """Test behavior when cache is empty."""
        module = reset_module_state
        module.contacts_cache = []

        result = await module.telegram_export_to_excel()

        assert "❌" in result
        assert "Nessun contatto in cache" in result

    async def test_export_default_filename(self, reset_module_state, sample_contacts_cache, tmp_path):
        """Test default filename generation with timestamp."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        # Patch SCRIPT_DIR to use tmp_path
        with patch.object(module, 'SCRIPT_DIR', str(tmp_path)):
            # Mock datetime.now() - need to patch the datetime class in the module
            mock_datetime = MagicMock()
            mock_datetime.now.return_value.strftime.return_value = "20240115_143045"
            with patch('telegram_mcp_server.datetime', mock_datetime):
                result = await module.telegram_export_to_excel()

                assert "telegram_contacts_20240115_143045.xlsx" in result
                assert "✅" in result
                assert os.path.exists(tmp_path / "telegram_contacts_20240115_143045.xlsx")

    async def test_export_custom_filename(self, reset_module_state, sample_contacts_cache, tmp_path):
        """Test export with custom filename."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        with patch.object(module, 'SCRIPT_DIR', str(tmp_path)):
            result = await module.telegram_export_to_excel("my_contacts.xlsx")

            assert "my_contacts.xlsx" in result
            assert os.path.exists(tmp_path / "my_contacts.xlsx")

    async def test_export_adds_xlsx_extension(self, reset_module_state, sample_contacts_cache, tmp_path):
        """Test that .xlsx extension is added if missing."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        with patch.object(module, 'SCRIPT_DIR', str(tmp_path)):
            result = await module.telegram_export_to_excel("my_contacts")

            assert "my_contacts.xlsx" in result
            assert os.path.exists(tmp_path / "my_contacts.xlsx")

    async def test_export_preserves_existing_xlsx(self, reset_module_state, sample_contacts_cache, tmp_path):
        """Test that .xlsx is not doubled if already present."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        with patch.object(module, 'SCRIPT_DIR', str(tmp_path)):
            result = await module.telegram_export_to_excel("test.xlsx")

            assert "test.xlsx" in result
            assert "test.xlsx.xlsx" not in result

    async def test_export_file_content(self, reset_module_state, sample_contacts_cache, tmp_path):
        """Test that exported file contains correct data (only categorized contacts)."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        with patch.object(module, 'SCRIPT_DIR', str(tmp_path)):
            await module.telegram_export_to_excel("test_content.xlsx")

            # Read the exported file
            df = pd.read_excel(tmp_path / "test_content.xlsx")

            # Check columns exist
            expected_columns = [
                'Nome', 'Username', 'Categoria', 'Azienda/Protocollo',
                'Note', 'Ultimo Contatto', 'Bio', 'Telegram ID'
            ]
            assert list(df.columns) == expected_columns

            # Check number of rows - only categorized contacts are exported
            # sample_contacts_cache has 2 categorized (Mario=Founder, Anna=Investor) and 2 uncategorized
            categorized_count = len([c for c in sample_contacts_cache if c.get('category') and c['category'].strip()])
            assert len(df) == categorized_count

    async def test_export_data_mapping(self, reset_module_state, tmp_path):
        """Test correct mapping of contact fields to Excel columns."""
        module = reset_module_state
        module.contacts_cache = [{
            'id': 123,
            'first_name': 'Test',
            'last_name': 'User',
            'username': '@testuser',
            'bio': 'Test bio',
            'last_message_date': '2024-01-15',
            'category': 'Developer',
            'company_protocol': 'TestCorp',
            'notes': 'Test notes'
        }]

        with patch.object(module, 'SCRIPT_DIR', str(tmp_path)):
            await module.telegram_export_to_excel("test_mapping.xlsx")

            df = pd.read_excel(tmp_path / "test_mapping.xlsx")

            assert df.iloc[0]['Nome'] == 'Test User'
            assert df.iloc[0]['Username'] == '@testuser'
            assert df.iloc[0]['Categoria'] == 'Developer'
            assert df.iloc[0]['Azienda/Protocollo'] == 'TestCorp'
            assert df.iloc[0]['Note'] == 'Test notes'
            assert df.iloc[0]['Ultimo Contatto'] == '2024-01-15'
            assert df.iloc[0]['Bio'] == 'Test bio'
            assert df.iloc[0]['Telegram ID'] == 123

    async def test_export_only_uncategorized_contacts_error(self, reset_module_state, tmp_path):
        """Test that export fails when all contacts are uncategorized."""
        module = reset_module_state
        module.contacts_cache = [{
            'id': 1,
            'first_name': 'Test',
            'last_name': 'User',
            'username': '@test',
            'bio': '',
            'last_message_date': '2024-01-15',
            'category': '',  # Empty category - will be excluded
            'company_protocol': '',
            'notes': ''
        }]

        with patch.object(module, 'SCRIPT_DIR', str(tmp_path)):
            result = await module.telegram_export_to_excel("test_uncat.xlsx")

            # Should return error because no categorized contacts
            assert "❌" in result
            assert "Nessun contatto categorizzato" in result
            # File should not be created
            assert not os.path.exists(tmp_path / "test_uncat.xlsx")

    async def test_export_bio_truncation(self, reset_module_state, tmp_path):
        """Test that bio is truncated to 200 characters."""
        module = reset_module_state
        long_bio = "A" * 500
        module.contacts_cache = [{
            'id': 1,
            'first_name': 'Test',
            'last_name': 'User',
            'username': '@test',
            'bio': long_bio,
            'last_message_date': '2024-01-15',
            'category': 'Dev',
            'company_protocol': '',
            'notes': ''
        }]

        with patch.object(module, 'SCRIPT_DIR', str(tmp_path)):
            await module.telegram_export_to_excel("test_bio.xlsx")

            df = pd.read_excel(tmp_path / "test_bio.xlsx")

            assert len(df.iloc[0]['Bio']) == 200

    async def test_export_sorting(self, reset_module_state, sample_contacts_cache, tmp_path):
        """Test that output is sorted by category then name."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        with patch.object(module, 'SCRIPT_DIR', str(tmp_path)):
            await module.telegram_export_to_excel("test_sort.xlsx")

            df = pd.read_excel(tmp_path / "test_sort.xlsx")

            # Check sorting - should be by Categoria first, then Nome
            categories = df['Categoria'].tolist()
            # Sorted categories should be in alphabetical order
            assert categories == sorted(categories) or all(
                categories[i] <= categories[i+1] for i in range(len(categories)-1)
            )

    async def test_export_statistics_output(self, reset_module_state, sample_contacts_cache, tmp_path):
        """Test that statistics are included in output."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        with patch.object(module, 'SCRIPT_DIR', str(tmp_path)):
            result = await module.telegram_export_to_excel("test_stats.xlsx")

            assert "📊 Contatti esportati:" in result
            assert "🚫 Contatti esclusi (non categorizzati):" in result
            assert "📈 Distribuzione categorie:" in result
            assert "Founder" in result  # From sample_contacts_cache
            assert "Investor" in result

    async def test_export_handles_missing_optional_fields(self, reset_module_state, tmp_path):
        """Test handling of contacts with missing optional fields but with a category."""
        module = reset_module_state
        module.contacts_cache = [{
            'id': 1,
            'first_name': 'Test',
            'last_name': '',
            'username': 'N/A',
            'bio': '',
            'last_message_date': 'N/A',
            'category': 'Developer',  # Must have category to be exported
            # Missing company_protocol, notes (using .get() with defaults)
        }]

        with patch.object(module, 'SCRIPT_DIR', str(tmp_path)):
            result = await module.telegram_export_to_excel("test_missing.xlsx")

            assert "✅" in result

            df = pd.read_excel(tmp_path / "test_missing.xlsx")
            assert df.iloc[0]['Categoria'] == 'Developer'
            # Empty cells are read as NaN by pandas
            assert pd.isna(df.iloc[0]['Azienda/Protocollo']) or df.iloc[0]['Azienda/Protocollo'] == ''
            assert pd.isna(df.iloc[0]['Note']) or df.iloc[0]['Note'] == ''

    async def test_export_contact_count_in_statistics(self, reset_module_state, sample_contacts_cache, tmp_path):
        """Test that contact count is correct in statistics."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        with patch.object(module, 'SCRIPT_DIR', str(tmp_path)):
            result = await module.telegram_export_to_excel("test_count.xlsx")

            # Count only categorized contacts (2 out of 4 in sample_contacts_cache)
            categorized_count = len([c for c in sample_contacts_cache if c.get('category') and c['category'].strip()])
            excluded_count = len(sample_contacts_cache) - categorized_count
            assert f"Contatti esportati: {categorized_count}" in result
            assert f"Contatti esclusi (non categorizzati): {excluded_count}" in result

    async def test_export_filepath_uses_script_dir(self, reset_module_state, sample_contacts_cache, tmp_path):
        """Test that filepath is constructed using SCRIPT_DIR."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        custom_dir = tmp_path / "custom_dir"
        custom_dir.mkdir()

        with patch.object(module, 'SCRIPT_DIR', str(custom_dir)):
            result = await module.telegram_export_to_excel("test_path.xlsx")

            expected_path = str(custom_dir / "test_path.xlsx")
            assert expected_path in result
            assert os.path.exists(custom_dir / "test_path.xlsx")


@pytest.mark.asyncio
class TestTelegramExportToExcelReturnFormat:
    """Test return message formats for telegram_export_to_excel."""

    async def test_success_message_format(self, reset_module_state, sample_contacts_cache, tmp_path):
        """Test the complete format of success message."""
        module = reset_module_state
        module.contacts_cache = sample_contacts_cache

        with patch.object(module, 'SCRIPT_DIR', str(tmp_path)):
            result = await module.telegram_export_to_excel("format_test.xlsx")

            # Check all parts are present
            assert "✅ File salvato:" in result
            assert "format_test.xlsx" in result
            assert "📊 Contatti esportati:" in result
            assert "🚫 Contatti esclusi (non categorizzati):" in result
            assert "📈 Distribuzione categorie:" in result
            assert "•" in result  # Bullet point for categories
