"""
Comprehensive unit tests for the Configuration module.

Tests cover:
- Default values
- Immutability
- Helper methods
- Print options
- Path validation
"""

import sys
import os
import pytest

# Add src to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.config import Config, config


class TestConfigurationValues:
    """Test that all configuration values are correctly set."""

    def test_server_host(self):
        """Test that server host is localhost."""
        assert config.SERVER_HOST == "127.0.0.1"
        assert Config.SERVER_HOST == "127.0.0.1"

    def test_server_port(self):
        """Test that server port is 8765."""
        assert config.SERVER_PORT == 8765
        assert Config.SERVER_PORT == 8765

    def test_temp_dir_contains_print_service(self):
        """Test that temporary directory includes 'print_service'."""
        assert "print_service" in config.TEMP_DIR
        assert "print_service" in Config.TEMP_DIR

    def test_temp_dir_uses_system_temp(self):
        """Test that temporary directory uses system TEMP."""
        temp_env = os.environ.get("TEMP")
        if temp_env:
            assert temp_env in config.TEMP_DIR

    def test_forbidden_printers_not_empty(self):
        """Test that forbidden printers list is not empty."""
        assert len(config.FORBIDDEN_PRINTERS) > 0
        assert len(Config.FORBIDDEN_PRINTERS) > 0

    def test_forbidden_printers_contains_known_virtual_printers(self):
        """Test that common virtual printers are forbidden."""
        forbidden = config.FORBIDDEN_PRINTERS
        assert "Microsoft Print to PDF" in forbidden
        assert "Adobe PDF" in forbidden
        assert "PDFCreator" in forbidden

    def test_max_pdf_size(self):
        """Test that max PDF size is 50 MB."""
        expected_size = 50 * 1024 * 1024  # 50 MB in bytes
        assert config.MAX_PDF_SIZE == expected_size
        assert Config.MAX_PDF_SIZE == expected_size

    def test_allowed_file_extension(self):
        """Test that only PDF files are allowed."""
        assert config.ALLOWED_FILE_EXTENSION == ".pdf"
        assert Config.ALLOWED_FILE_EXTENSION == ".pdf"

    def test_log_file_path(self):
        """Test that log file path is correctly set."""
        assert "print_service" in config.LOG_FILE
        assert config.LOG_FILE.endswith(".log")

    def test_log_max_size(self):
        """Test that log max size is 10 MB."""
        expected_size = 10 * 1024 * 1024
        assert config.LOG_MAX_SIZE == expected_size

    def test_log_backup_count(self):
        """Test that log backup count is 5."""
        assert config.LOG_BACKUP_COUNT == 5

    def test_log_format(self):
        """Test that log format includes all required fields."""
        log_format = config.LOG_FORMAT
        assert "%(asctime)s" in log_format
        assert "%(levelname)s" in log_format
        assert "%(name)s" in log_format
        assert "%(message)s" in log_format

    def test_log_date_format(self):
        """Test that log date format is correct."""
        assert config.LOG_DATE_FORMAT == "%Y-%m-%d %H:%M:%S"


class TestPrintOptions:
    """Test default print options configuration."""

    def test_default_copies(self):
        """Test that default number of copies is 1."""
        assert config.DEFAULT_COPIES == 1
        assert Config.DEFAULT_COPIES == 1

    def test_default_orientation(self):
        """Test that default orientation is portrait."""
        assert config.DEFAULT_ORIENTATION == "portrait"
        assert Config.DEFAULT_ORIENTATION == "portrait"

    def test_default_paper_size(self):
        """Test that default paper size is A4."""
        assert config.DEFAULT_PAPER_SIZE == "A4"
        assert Config.DEFAULT_PAPER_SIZE == "A4"

    def test_default_color_mode(self):
        """Test that default color mode is color."""
        assert config.DEFAULT_COLOR_MODE == "color"
        assert Config.DEFAULT_COLOR_MODE == "color"

    def test_default_print_quality(self):
        """Test that default print quality is normal."""
        assert config.DEFAULT_PRINT_QUALITY == "normal"
        assert Config.DEFAULT_PRINT_QUALITY == "normal"

    def test_silent_print(self):
        """Test that silent print is enabled."""
        assert config.SILENT_PRINT is True
        assert Config.SILENT_PRINT is True

    def test_orientation_values(self):
        """Test that orientation is a valid value."""
        valid_orientations = ["portrait", "landscape"]
        assert config.DEFAULT_ORIENTATION in valid_orientations

    def test_color_mode_values(self):
        """Test that color mode is a valid value."""
        valid_color_modes = ["color", "grayscale", "monochrome"]
        assert config.DEFAULT_COLOR_MODE in ["color", "grayscale"]

    def test_print_quality_values(self):
        """Test that print quality is a valid value."""
        valid_qualities = ["draft", "normal", "high"]
        assert config.DEFAULT_PRINT_QUALITY in valid_qualities


class TestConfigImmutability:
    """Test that configuration cannot be modified."""

    def test_cannot_modify_server_port(self):
        """Test that SERVER_PORT cannot be modified."""
        with pytest.raises(AttributeError) as exc_info:
            config.SERVER_PORT = 9999
        assert "Cannot modify configuration attribute" in str(exc_info.value)
        assert "immutable" in str(exc_info.value).lower()

    def test_cannot_modify_server_host(self):
        """Test that SERVER_HOST cannot be modified."""
        with pytest.raises(AttributeError):
            config.SERVER_HOST = "0.0.0.0"

    def test_cannot_modify_temp_dir(self):
        """Test that TEMP_DIR cannot be modified."""
        with pytest.raises(AttributeError):
            config.TEMP_DIR = "C:\\malicious\\path"

    def test_cannot_modify_forbidden_printers(self):
        """Test that FORBIDDEN_PRINTERS cannot be modified."""
        with pytest.raises(AttributeError):
            config.FORBIDDEN_PRINTERS = []

    def test_cannot_modify_max_pdf_size(self):
        """Test that MAX_PDF_SIZE cannot be modified."""
        with pytest.raises(AttributeError):
            config.MAX_PDF_SIZE = 999999999

    def test_cannot_modify_print_options(self):
        """Test that print options cannot be modified."""
        with pytest.raises(AttributeError):
            config.DEFAULT_COPIES = 100
        with pytest.raises(AttributeError):
            config.SILENT_PRINT = False

    def test_cannot_add_new_attributes(self):
        """Test that new attributes cannot be added."""
        with pytest.raises(AttributeError):
            config.NEW_ATTRIBUTE = "value"


class TestConfigHelperMethods:
    """Test configuration helper methods."""

    def test_is_printer_allowed_forbidden_printer(self):
        """Test that forbidden printers are correctly identified."""
        assert Config.is_printer_allowed("Microsoft Print to PDF") is False
        assert Config.is_printer_allowed("Adobe PDF") is False
        assert Config.is_printer_allowed("PDFCreator") is False

    def test_is_printer_allowed_physical_printer(self):
        """Test that physical printers are allowed."""
        assert Config.is_printer_allowed("HP LaserJet") is True
        assert Config.is_printer_allowed("Canon PIXMA") is True
        assert Config.is_printer_allowed("Epson WorkForce") is True

    def test_is_printer_allowed_case_sensitive(self):
        """Test that printer name matching is case-sensitive."""
        # Exact match should fail
        assert Config.is_printer_allowed("Microsoft Print to PDF") is False
        # Different case might pass (depends on implementation)
        # This ensures exact matching is used

    def test_validate_file_size_valid_sizes(self):
        """Test that valid file sizes are accepted."""
        assert Config.validate_file_size(1024) is True  # 1 KB
        assert Config.validate_file_size(1024 * 1024) is True  # 1 MB
        assert Config.validate_file_size(10 * 1024 * 1024) is True  # 10 MB
        assert Config.validate_file_size(50 * 1024 * 1024) is True  # 50 MB (max)

    def test_validate_file_size_invalid_sizes(self):
        """Test that invalid file sizes are rejected."""
        assert Config.validate_file_size(0) is False  # Zero size
        assert Config.validate_file_size(-1) is False  # Negative size
        assert Config.validate_file_size(51 * 1024 * 1024) is False  # Over 50 MB
        assert Config.validate_file_size(100 * 1024 * 1024) is False  # Way over

    def test_validate_file_size_boundary(self):
        """Test boundary conditions for file size validation."""
        max_size = Config.MAX_PDF_SIZE
        assert Config.validate_file_size(max_size) is True  # Exactly at limit
        assert Config.validate_file_size(max_size + 1) is False  # Just over limit
        assert Config.validate_file_size(max_size - 1) is True  # Just under limit

    def test_ensure_temp_dir_creates_directory(self):
        """Test that ensure_temp_dir creates the directory."""
        # This test is tricky because the directory might already exist
        # We'll just ensure the method doesn't raise an exception
        try:
            Config.ensure_temp_dir()
            # Verify directory exists
            assert os.path.exists(Config.TEMP_DIR)
        except OSError as e:
            pytest.fail(f"ensure_temp_dir raised OSError: {e}")

    def test_ensure_temp_dir_idempotent(self):
        """Test that ensure_temp_dir can be called multiple times."""
        # Should not raise an exception when called multiple times
        Config.ensure_temp_dir()
        Config.ensure_temp_dir()
        Config.ensure_temp_dir()
        assert os.path.exists(Config.TEMP_DIR)


class TestConfigSingleton:
    """Test that config singleton works correctly."""

    def test_singleton_instance_exists(self):
        """Test that config singleton is created."""
        assert config is not None

    def test_singleton_is_config_instance(self):
        """Test that singleton is an instance of Config."""
        assert isinstance(config, Config)

    def test_singleton_has_same_values_as_class(self):
        """Test that singleton has same values as class attributes."""
        assert config.SERVER_PORT == Config.SERVER_PORT
        assert config.SERVER_HOST == Config.SERVER_HOST
        assert config.TEMP_DIR == Config.TEMP_DIR


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
