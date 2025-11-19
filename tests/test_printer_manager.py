"""
Comprehensive unit tests for the PrinterManager module.

Tests cover:
- Printer enumeration and filtering
- Printer selection and persistence
- Printer validation and availability
- Configuration file management
- Error handling
"""

import sys
import os
import json
import tempfile
from unittest.mock import Mock, patch, MagicMock
import pytest

# Add src to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.printing.printer_manager import PrinterManager


@pytest.fixture(autouse=True)
def clean_printer_config():
    """Clean up printer config between tests."""
    import shutil
    from src.config import config
    
    yield  # Run test
    
    # Cleanup after test
    config_file = os.path.join(config.TEMP_DIR, "printer_config.json")
    if os.path.exists(config_file):
        try:
            os.remove(config_file)
        except:
            pass


class TestPrinterListing:
    """Test printer enumeration and filtering."""

    @patch('win32print.EnumPrinters')
    def test_list_printers_returns_physical_printers(self, mock_enum):
        """Test that list_printers returns only physical printers."""
        # Mock printer data: (flags, description, name, comment)
        mock_enum.return_value = [
            (0, "", "HP LaserJet", ""),
            (0, "", "Canon PIXMA", ""),
            (0, "", "Epson WorkForce", ""),
        ]

        pm = PrinterManager()
        printers = pm.list_printers()

        assert len(printers) == 3
        assert "HP LaserJet" in printers
        assert "Canon PIXMA" in printers
        assert "Epson WorkForce" in printers

    @patch('win32print.EnumPrinters')
    def test_list_printers_filters_forbidden_printers(self, mock_enum):
        """Test that forbidden printers are filtered out."""
        mock_enum.return_value = [
            (0, "", "HP LaserJet", ""),
            (0, "", "Microsoft Print to PDF", ""),  # Forbidden
            (0, "", "Adobe PDF", ""),  # Forbidden
            (0, "", "Canon PIXMA", ""),
        ]

        pm = PrinterManager()
        printers = pm.list_printers()

        assert len(printers) == 2
        assert "HP LaserJet" in printers
        assert "Canon PIXMA" in printers
        assert "Microsoft Print to PDF" not in printers
        assert "Adobe PDF" not in printers

    @patch('win32print.EnumPrinters')
    def test_list_printers_returns_sorted_list(self, mock_enum):
        """Test that printer list is sorted alphabetically."""
        mock_enum.return_value = [
            (0, "", "Zebra Printer", ""),
            (0, "", "Apple Printer", ""),
            (0, "", "Motorola Printer", ""),
        ]

        pm = PrinterManager()
        printers = pm.list_printers()

        assert printers == ["Apple Printer", "Motorola Printer", "Zebra Printer"]

    @patch('win32print.EnumPrinters')
    def test_list_printers_returns_empty_if_no_printers(self, mock_enum):
        """Test empty list when no printers available."""
        mock_enum.return_value = []

        pm = PrinterManager()
        printers = pm.list_printers()

        assert printers == []

    @patch('win32print.EnumPrinters')
    def test_list_printers_handles_enum_error(self, mock_enum):
        """Test error handling when enumeration fails."""
        mock_enum.side_effect = Exception("Enumeration failed")

        pm = PrinterManager()

        with pytest.raises(Exception):
            pm.list_printers()


class TestPrinterSelection:
    """Test printer selection and configuration."""

    @patch('win32print.OpenPrinter')
    @patch('win32print.ClosePrinter')
    def test_set_default_printer_success(self, mock_close, mock_open):
        """Test successful printer selection."""
        mock_open.return_value = 123  # Mock handle

        with tempfile.TemporaryDirectory() as temp_dir:
            with patch('src.printing.printer_manager.PrinterManager._load_printer_config', return_value=None):
                with patch.object(PrinterManager, '_save_printer_config'):
                    pm = PrinterManager()
                    result = pm.set_default_printer("HP LaserJet")

                    assert result is True
                    assert pm.get_default_printer() == "HP LaserJet"

    @patch('win32print.OpenPrinter')
    def test_set_default_printer_rejects_forbidden_printer(self, mock_open):
        """Test that forbidden printers are rejected."""
        pm = PrinterManager()
        result = pm.set_default_printer("Microsoft Print to PDF")

        assert result is False
        assert pm.get_default_printer() is None

    @patch('win32print.OpenPrinter')
    def test_set_default_printer_rejects_nonexistent_printer(self, mock_open):
        """Test that nonexistent printers are rejected."""
        mock_open.side_effect = Exception("Printer not found")

        pm = PrinterManager()
        result = pm.set_default_printer("NonExistent Printer")

        assert result is False

    @patch('win32print.OpenPrinter')
    def test_set_default_printer_rejects_empty_name(self, mock_open):
        """Test that empty printer name is rejected."""
        pm = PrinterManager()

        assert pm.set_default_printer("") is False
        assert pm.set_default_printer(None) is False

    @patch('win32print.OpenPrinter')
    @patch('win32print.ClosePrinter')
    def test_set_default_printer_persists_to_file(self, mock_close, mock_open):
        """Test that printer selection is persisted."""
        mock_open.return_value = 123

        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "printer_config.json")

            # Ensure file doesn't exist (but don't fail if it doesn't)
            try:
                if os.path.exists(config_file):
                    os.remove(config_file)
            except (OSError, FileNotFoundError):
                pass

            with patch('src.config.config.Config.TEMP_DIR', temp_dir):
                # Don't mock _load_printer_config, let it load from file
                pm = PrinterManager()
                result = pm.set_default_printer("HP LaserJet")

                assert result is True
                assert pm.get_default_printer() == "HP LaserJet"

                # Verify file was created
                assert os.path.exists(config_file)

                # Verify file content
                with open(config_file, 'r') as f:
                    data = json.load(f)
                    assert data["default_printer"] == "HP LaserJet"


class TestPrinterRetrieval:
    """Test printer retrieval and validation."""

    @patch('win32print.OpenPrinter')
    @patch('win32print.ClosePrinter')
    def test_get_default_printer_returns_saved_printer(self, mock_close, mock_open):
        """Test that get_default_printer returns the saved printer."""
        mock_open.return_value = 123

        with patch.object(PrinterManager, '_load_printer_config', return_value="HP LaserJet"):
            pm = PrinterManager()
            assert pm.get_default_printer() == "HP LaserJet"

    def test_get_default_printer_returns_none_if_not_set(self):
        """Test that None is returned when no printer is set."""
        with patch.object(PrinterManager, '_load_printer_config', return_value=None):
            pm = PrinterManager()
            assert pm.get_default_printer() is None

    @patch('win32print.OpenPrinter')
    def test_get_default_printer_returns_none_if_printer_removed(self, mock_open):
        """Test that None is returned if saved printer is no longer available."""
        mock_open.side_effect = Exception("Printer not found")

        with patch.object(PrinterManager, '_load_printer_config', return_value="Removed Printer"):
            pm = PrinterManager()
            assert pm.get_default_printer() is None


class TestPrinterAvailability:
    """Test printer availability checking."""

    @patch('win32print.OpenPrinter')
    @patch('win32print.ClosePrinter')
    def test_is_printer_available_returns_true_for_existing_printer(self, mock_close, mock_open):
        """Test that available printer returns True."""
        mock_open.return_value = 123

        pm = PrinterManager()
        assert pm.is_printer_available("HP LaserJet") is True

    @patch('win32print.OpenPrinter')
    def test_is_printer_available_returns_false_for_nonexistent_printer(self, mock_open):
        """Test that nonexistent printer returns False."""
        import pywintypes
        mock_open.side_effect = pywintypes.error("Printer not found")

        pm = PrinterManager()
        assert pm.is_printer_available("NonExistent Printer") is False

    def test_is_printer_available_returns_false_for_empty_name(self):
        """Test that empty name returns False."""
        pm = PrinterManager()

        assert pm.is_printer_available("") is False
        assert pm.is_printer_available(None) is False


class TestConfigurationPersistence:
    """Test configuration file loading and saving."""

    def test_load_printer_config_returns_saved_printer(self):
        """Test loading saved configuration."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "printer_config.json")

            # Ensure directory exists
            os.makedirs(temp_dir, exist_ok=True)

            # Create config file
            with open(config_file, 'w') as f:
                json.dump({"default_printer": "HP LaserJet"}, f)

            # Patch TEMP_DIR before creating PrinterManager
            with patch('src.config.config.Config.TEMP_DIR', temp_dir):
                # Also need to mock win32print.OpenPrinter since PrinterManager.__init__ calls is_printer_available
                with patch('win32print.OpenPrinter', return_value=123):
                    with patch('win32print.ClosePrinter'):
                        # Force reload by creating new instance
                        pm = PrinterManager()
                        loaded = pm._load_printer_config()

                        assert loaded == "HP LaserJet"

    def test_load_printer_config_returns_none_if_file_missing(self):
        """Test loading when config file doesn't exist."""
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch('src.config.config.Config.TEMP_DIR', temp_dir):
                pm = PrinterManager()
                loaded = pm._load_printer_config()

                assert loaded is None

    def test_load_printer_config_handles_corrupted_file(self):
        """Test handling of corrupted configuration file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "printer_config.json")

            # Create corrupted file
            with open(config_file, 'w') as f:
                f.write("{ invalid json }")

            with patch('src.config.config.Config.TEMP_DIR', temp_dir):
                pm = PrinterManager()
                loaded = pm._load_printer_config()

                assert loaded is None

    def test_save_printer_config_creates_file(self):
        """Test that save creates configuration file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "printer_config.json")

            # Ensure file doesn't exist before test (but don't fail if it doesn't)
            try:
                if os.path.exists(config_file):
                    os.remove(config_file)
            except (OSError, FileNotFoundError):
                pass

            with patch('src.config.config.Config.TEMP_DIR', temp_dir):
                pm = PrinterManager()
                pm._save_printer_config("HP LaserJet")

                assert os.path.exists(config_file)

                with open(config_file, 'r') as f:
                    data = json.load(f)
                    assert data["default_printer"] == "HP LaserJet"


class TestPrinterManagerIntegration:
    """Test full lifecycle scenarios."""

    @patch('win32print.EnumPrinters')
    @patch('win32print.OpenPrinter')
    @patch('win32print.ClosePrinter')
    def test_full_lifecycle(self, mock_close, mock_open, mock_enum):
        """Test complete printer management lifecycle."""
        mock_enum.return_value = [
            (0, "", "HP LaserJet", ""),
            (0, "", "Canon PIXMA", ""),
        ]
        mock_open.return_value = 123

        with tempfile.TemporaryDirectory() as temp_dir:
            config_file = os.path.join(temp_dir, "printer_config.json")

            # Clean up before test (but don't fail if it doesn't exist)
            try:
                if os.path.exists(config_file):
                    os.remove(config_file)
            except (OSError, FileNotFoundError):
                pass

            with patch('src.config.config.Config.TEMP_DIR', temp_dir):
                pm = PrinterManager()

                # List printers
                printers = pm.list_printers()
                assert len(printers) == 2

                # Set default printer
                assert pm.set_default_printer("HP LaserJet") is True

                # Get default printer
                assert pm.get_default_printer() == "HP LaserJet"

                # Verify persistence - create new instance
                pm2 = PrinterManager()
                assert pm2.get_default_printer() == "HP LaserJet"


class TestPrinterManagerRepresentation:
    """Test string representation."""

    def test_repr_with_default_printer(self):
        """Test __repr__ with default printer set."""
        with patch.object(PrinterManager, '_load_printer_config', return_value="HP LaserJet"):
            with patch('win32print.OpenPrinter', return_value=123):
                with patch('win32print.ClosePrinter'):
                    pm = PrinterManager()

                    repr_str = repr(pm)
                    assert "PrinterManager" in repr_str
                    assert "HP LaserJet" in repr_str

    def test_repr_without_default_printer(self):
        """Test __repr__ without default printer."""
        with patch.object(PrinterManager, '_load_printer_config', return_value=None):
            pm = PrinterManager()

            repr_str = repr(pm)
            assert "PrinterManager" in repr_str
            assert "None" in repr_str


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
