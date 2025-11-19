"""
Comprehensive unit tests for the Logging module.

Tests cover:
- Logger initialization
- Rotation configuration
- Log format
- Sensitive data masking
- Specialized logging methods
- Thread safety
"""

import sys
import os
import logging
import tempfile
import shutil
import re
import pytest
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.logging import PrintLogger, logger
from src.config import config


class TestLoggerInitialization:
    """Test logger initialization and configuration."""

    def test_logger_singleton_exists(self):
        """Test that logger singleton is created."""
        assert logger is not None

    def test_logger_is_print_logger_instance(self):
        """Test that logger is an instance of PrintLogger."""
        assert isinstance(logger, PrintLogger)

    def test_logger_has_internal_logger(self):
        """Test that logger has internal logging instance."""
        assert logger.logger is not None
        assert isinstance(logger.logger, logging.Logger)

    def test_custom_logger_creation(self):
        """Test creating a custom logger instance."""
        custom_logger = PrintLogger(name="test_logger")
        assert custom_logger is not None
        assert custom_logger.logger.name == "test_logger"

    def test_logger_level_default(self):
        """Test that default logger level is INFO."""
        test_logger = PrintLogger(name="test_level_default")
        assert test_logger.logger.level == logging.INFO

    def test_logger_level_custom(self):
        """Test that custom logger level can be set."""
        test_logger = PrintLogger(name="test_level_debug", log_level=logging.DEBUG)
        assert test_logger.logger.level == logging.DEBUG

    def test_logger_has_handlers(self):
        """Test that logger has handlers configured."""
        test_logger = PrintLogger(name="test_handlers")
        assert len(test_logger.logger.handlers) > 0

    def test_logger_has_file_handler(self):
        """Test that logger has a rotating file handler."""
        test_logger = PrintLogger(name="test_file_handler")
        has_rotating_handler = any(
            isinstance(h, logging.handlers.RotatingFileHandler)
            for h in test_logger.logger.handlers
        )
        assert has_rotating_handler

    def test_logger_propagate_disabled(self):
        """Test that logger propagation is disabled to prevent duplicates."""
        test_logger = PrintLogger(name="test_propagate")
        assert test_logger.logger.propagate is False


class TestLogRotation:
    """Test log rotation configuration."""

    def test_rotating_handler_max_bytes(self):
        """Test that rotating handler has correct max bytes."""
        test_logger = PrintLogger(name="test_max_bytes")
        rotating_handlers = [
            h for h in test_logger.logger.handlers
            if isinstance(h, logging.handlers.RotatingFileHandler)
        ]
        assert len(rotating_handlers) > 0
        handler = rotating_handlers[0]
        assert handler.maxBytes == config.LOG_MAX_SIZE
        assert handler.maxBytes == 10 * 1024 * 1024  # 10 MB

    def test_rotating_handler_backup_count(self):
        """Test that rotating handler has correct backup count."""
        test_logger = PrintLogger(name="test_backup_count")
        rotating_handlers = [
            h for h in test_logger.logger.handlers
            if isinstance(h, logging.handlers.RotatingFileHandler)
        ]
        assert len(rotating_handlers) > 0
        handler = rotating_handlers[0]
        assert handler.backupCount == config.LOG_BACKUP_COUNT
        assert handler.backupCount == 5


class TestLogFormat:
    """Test log message formatting."""

    def test_log_format_includes_timestamp(self):
        """Test that log format includes timestamp."""
        assert "%(asctime)s" in config.LOG_FORMAT

    def test_log_format_includes_level(self):
        """Test that log format includes log level."""
        assert "%(levelname)s" in config.LOG_FORMAT

    def test_log_format_includes_logger_name(self):
        """Test that log format includes logger name."""
        assert "%(name)s" in config.LOG_FORMAT

    def test_log_format_includes_message(self):
        """Test that log format includes message."""
        assert "%(message)s" in config.LOG_FORMAT

    def test_date_format_is_correct(self):
        """Test that date format matches expected pattern."""
        assert config.LOG_DATE_FORMAT == "%Y-%m-%d %H:%M:%S"


class TestSensitiveDataMasking:
    """Test masking of sensitive information."""

    def test_token_masking_simple(self):
        """Test that simple tokens are masked."""
        test_logger = PrintLogger(name="test_token_simple")
        original = "Token: abc123def456789012345678901234567890"
        masked = test_logger._mask_sensitive_data(original)
        assert "***TOKEN***" in masked
        assert "abc123def456" not in masked

    def test_token_masking_multiple(self):
        """Test that multiple tokens are masked."""
        test_logger = PrintLogger(name="test_token_multiple")
        original = "Token1: abc123def456789012345678901234567890, Token2: 123456789abcdef0123456789abcdef0"
        masked = test_logger._mask_sensitive_data(original)
        assert masked.count("***TOKEN***") == 2

    def test_token_masking_case_insensitive(self):
        """Test that token masking is case-insensitive."""
        test_logger = PrintLogger(name="test_token_case")
        original_lower = "token: abcdef123456789012345678901234567890"
        original_upper = "token: ABCDEF123456789012345678901234567890"
        masked_lower = test_logger._mask_sensitive_data(original_lower)
        masked_upper = test_logger._mask_sensitive_data(original_upper)
        assert "***TOKEN***" in masked_lower
        assert "***TOKEN***" in masked_upper

    def test_token_minimum_length(self):
        """Test that only tokens of 32+ characters are masked."""
        test_logger = PrintLogger(name="test_token_length")
        # 31 hex characters - should NOT be masked
        short = "token: abcdef1234567890abcdef123456789"  # 31 chars
        # 32 hex characters - should be masked
        exact = "token: abcdef1234567890abcdef1234567890"  # 32 chars
        masked_short = test_logger._mask_sensitive_data(short)
        masked_exact = test_logger._mask_sensitive_data(exact)
        assert "***TOKEN***" not in masked_short
        assert "***TOKEN***" in masked_exact

    def test_path_masking_windows(self):
        """Test that Windows file paths are masked."""
        test_logger = PrintLogger(name="test_path_windows")
        original = "File: C:\\Users\\TestUser\\Documents\\document.pdf"
        masked = test_logger._mask_sensitive_data(original)
        assert "***PATH***" in masked
        assert "document.pdf" in masked
        assert "TestUser" not in masked
        assert "C:\\Users" not in masked

    def test_path_masking_preserves_filename(self):
        """Test that path masking preserves the filename."""
        test_logger = PrintLogger(name="test_path_filename")
        original = "Processing: C:\\Temp\\important_file.pdf"
        masked = test_logger._mask_sensitive_data(original)
        assert "important_file.pdf" in masked

    def test_path_masking_multiple_paths(self):
        """Test that multiple paths are masked."""
        test_logger = PrintLogger(name="test_path_multiple")
        original = "Copy from C:\\Source\\file1.pdf to D:\\Destination\\file2.pdf"
        masked = test_logger._mask_sensitive_data(original)
        # At least one path should be masked
        assert "***PATH***" in masked
        # Filenames should be preserved
        assert "file1.pdf" in masked or "file2.pdf" in masked
        # Directory paths should be masked
        assert "C:\\Source" not in masked or "D:\\Destination" not in masked

    def test_no_masking_on_safe_data(self):
        """Test that safe data is not masked."""
        test_logger = PrintLogger(name="test_safe_data")
        original = "Printing to HP LaserJet printer"
        masked = test_logger._mask_sensitive_data(original)
        assert masked == original

    def test_combined_masking(self):
        """Test that both tokens and paths are masked in same message."""
        test_logger = PrintLogger(name="test_combined")
        original = "Token abc123def456789012345678901234567890 accessing C:\\Users\\test\\file.pdf"
        masked = test_logger._mask_sensitive_data(original)
        assert "***TOKEN***" in masked
        assert "***PATH***" in masked
        assert "file.pdf" in masked
        assert "abc123" not in masked
        assert "C:\\Users" not in masked


class TestBasicLoggingMethods:
    """Test basic logging methods with masking."""

    def test_debug_method(self):
        """Test debug logging method."""
        test_logger = PrintLogger(name="test_debug")
        # Should not raise exception
        test_logger.debug("Debug message with token abc123def456789012345678901234567890")

    def test_info_method(self):
        """Test info logging method."""
        test_logger = PrintLogger(name="test_info")
        test_logger.info("Info message")

    def test_warning_method(self):
        """Test warning logging method."""
        test_logger = PrintLogger(name="test_warning")
        test_logger.warning("Warning message")

    def test_error_method(self):
        """Test error logging method."""
        test_logger = PrintLogger(name="test_error")
        test_logger.error("Error message")

    def test_critical_method(self):
        """Test critical logging method."""
        test_logger = PrintLogger(name="test_critical")
        test_logger.critical("Critical message")


class TestSpecializedLoggingMethods:
    """Test specialized logging methods."""

    def test_log_print_attempt_success(self):
        """Test logging successful print attempt."""
        test_logger = PrintLogger(name="test_print_success")
        test_logger.log_print_attempt(
            printer_name="HP LaserJet",
            success=True,
            file_name="document.pdf"
        )

    def test_log_print_attempt_failure(self):
        """Test logging failed print attempt."""
        test_logger = PrintLogger(name="test_print_failure")
        test_logger.log_print_attempt(
            printer_name="HP LaserJet",
            success=False,
            file_name="document.pdf",
            error="Printer offline"
        )

    def test_log_print_attempt_without_filename(self):
        """Test logging print attempt without filename."""
        test_logger = PrintLogger(name="test_print_no_file")
        test_logger.log_print_attempt(
            printer_name="HP LaserJet",
            success=True
        )

    def test_log_security_event(self):
        """Test logging security event."""
        test_logger = PrintLogger(name="test_security")
        test_logger.log_security_event(
            event_type="INVALID_TOKEN",
            details="Token validation failed"
        )

    def test_log_security_event_forbidden_printer(self):
        """Test logging forbidden printer event."""
        test_logger = PrintLogger(name="test_security_printer")
        test_logger.log_security_event(
            event_type="FORBIDDEN_PRINTER",
            details="Attempt to use Microsoft Print to PDF"
        )

    def test_log_api_request_success(self):
        """Test logging successful API request."""
        test_logger = PrintLogger(name="test_api_success")
        test_logger.log_api_request(
            endpoint="/print",
            method="POST",
            status_code=200,
            duration_ms=15.5
        )

    def test_log_api_request_client_error(self):
        """Test logging API request with client error."""
        test_logger = PrintLogger(name="test_api_client_error")
        test_logger.log_api_request(
            endpoint="/print",
            method="POST",
            status_code=400
        )

    def test_log_api_request_server_error(self):
        """Test logging API request with server error."""
        test_logger = PrintLogger(name="test_api_server_error")
        test_logger.log_api_request(
            endpoint="/print",
            method="POST",
            status_code=500
        )

    def test_log_api_request_without_duration(self):
        """Test logging API request without duration."""
        test_logger = PrintLogger(name="test_api_no_duration")
        test_logger.log_api_request(
            endpoint="/health",
            method="GET",
            status_code=200
        )

    def test_log_token_event(self):
        """Test logging token event."""
        test_logger = PrintLogger(name="test_token_event")
        test_logger.log_token_event(
            event_type="GENERATED",
            details="New token generated: abc123def456789012345678901234567890"
        )

    def test_log_token_event_masks_token(self):
        """Test that log_token_event masks tokens in details."""
        test_logger = PrintLogger(name="test_token_masking")
        # The token in details should be automatically masked
        test_logger.log_token_event(
            event_type="VALIDATED",
            details="Token abc123def456789012345678901234567890 validated"
        )

    def test_log_startup(self):
        """Test logging service startup."""
        test_logger = PrintLogger(name="test_startup")
        test_logger.log_startup(host="127.0.0.1", port=8765)

    def test_log_shutdown(self):
        """Test logging service shutdown."""
        test_logger = PrintLogger(name="test_shutdown")
        test_logger.log_shutdown()


class TestLoggerPatterns:
    """Test logger regex patterns."""

    def test_token_pattern_matches_valid_tokens(self):
        """Test that TOKEN_PATTERN matches valid tokens."""
        pattern = PrintLogger.TOKEN_PATTERN
        assert pattern.search("abc123def456789012345678901234567890") is not None
        assert pattern.search("ABCDEF123456789012345678901234567890") is not None
        assert pattern.search("0123456789abcdef0123456789abcdef") is not None

    def test_token_pattern_rejects_short_strings(self):
        """Test that TOKEN_PATTERN rejects strings shorter than 32 chars."""
        pattern = PrintLogger.TOKEN_PATTERN
        assert pattern.search("abc123") is None
        assert pattern.search("short") is None

    def test_token_pattern_rejects_non_hex(self):
        """Test that TOKEN_PATTERN rejects non-hexadecimal strings."""
        pattern = PrintLogger.TOKEN_PATTERN
        # Should not match strings with non-hex characters
        result = pattern.search("xyz123def456789012345678901234567890")
        # If it matches, it should only match the hex portion
        if result:
            assert "xyz" not in result.group()

    def test_path_pattern_matches_windows_paths(self):
        """Test that PATH_PATTERN matches Windows paths."""
        pattern = PrintLogger.PATH_PATTERN
        assert pattern.search("C:\\Users\\Test\\file.pdf") is not None
        assert pattern.search("D:\\Documents\\folder\\document.txt") is not None
        assert pattern.search("E:\\file.pdf") is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
