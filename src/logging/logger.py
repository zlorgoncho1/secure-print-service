"""
Logging module for the Secure Print Service.

Provides centralized logging with automatic rotation, sensitive data masking,
and specialized logging methods for different event types.
"""

import logging
import re
import os
from logging.handlers import RotatingFileHandler
from typing import Optional
from pathlib import Path


class PrintLogger:
    """
    Thread-safe logger with sensitive data masking and log rotation.

    Features:
    - Automatic log rotation (10 MB max per file, 5 backup files)
    - Sensitive data masking (tokens, file paths, etc.)
    - Specialized logging methods for different event types
    - Thread-safe operation for concurrent requests
    """

    # Regex patterns for sensitive data masking
    TOKEN_PATTERN = re.compile(r'[a-f0-9]{32,}', re.IGNORECASE)
    PATH_PATTERN = re.compile(r'[A-Za-z]:\\(?:[^\\/:*?"<>|\r\n]+\\)*[^\\/:*?"<>|\r\n]*')

    def __init__(self, name: str = "print_service", log_level: int = logging.INFO):
        """
        Initialize the logger with rotation and formatting.

        Args:
            name: Logger name (default: "print_service")
            log_level: Logging level (default: INFO)
        """
        self.logger = logging.getLogger(name)
        self.logger.setLevel(log_level)
        self.logger.propagate = False  # Prevent duplicate logs

        # Import config here to avoid circular imports
        from src.config import config

        # Ensure log directory exists
        log_dir = os.path.dirname(config.LOG_FILE)
        os.makedirs(log_dir, exist_ok=True)

        # Remove existing handlers to avoid duplicates
        if self.logger.handlers:
            self.logger.handlers.clear()

        # Create rotating file handler
        file_handler = RotatingFileHandler(
            filename=config.LOG_FILE,
            maxBytes=config.LOG_MAX_SIZE,
            backupCount=config.LOG_BACKUP_COUNT,
            encoding='utf-8'
        )
        file_handler.setLevel(log_level)

        # Create formatter
        formatter = logging.Formatter(
            fmt=config.LOG_FORMAT,
            datefmt=config.LOG_DATE_FORMAT
        )
        file_handler.setFormatter(formatter)

        # Add handler to logger
        self.logger.addHandler(file_handler)

        # Also add console handler for development
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)

    def _mask_sensitive_data(self, message: str) -> str:
        """
        Mask sensitive information in log messages.

        Args:
            message: Original log message

        Returns:
            Message with sensitive data masked
        """
        # Mask tokens (hexadecimal strings 32+ chars)
        message = self.TOKEN_PATTERN.sub('***TOKEN***', message)

        # Mask file paths (keep only filename)
        def mask_path(match):
            path = match.group(0)
            return f"***PATH***/{Path(path).name}"

        message = self.PATH_PATTERN.sub(mask_path, message)

        return message

    def debug(self, message: str):
        """Log debug message with masking."""
        self.logger.debug(self._mask_sensitive_data(message))

    def info(self, message: str):
        """Log info message with masking."""
        self.logger.info(self._mask_sensitive_data(message))

    def warning(self, message: str):
        """Log warning message with masking."""
        self.logger.warning(self._mask_sensitive_data(message))

    def error(self, message: str):
        """Log error message with masking."""
        self.logger.error(self._mask_sensitive_data(message))

    def critical(self, message: str):
        """Log critical message with masking."""
        self.logger.critical(self._mask_sensitive_data(message))

    def log_print_attempt(
        self,
        printer_name: str,
        success: bool,
        file_name: Optional[str] = None,
        error: Optional[str] = None
    ):
        """
        Log a print attempt with standardized format.

        Args:
            printer_name: Name of the target printer
            success: Whether the print was successful
            file_name: Name of the file being printed (optional)
            error: Error message if failed (optional)
        """
        status = "SUCCESS" if success else "FAILED"
        message = f"Print attempt [{status}] - Printer: {printer_name}"

        if file_name:
            message += f" - File: {file_name}"

        if error:
            message += f" - Error: {error}"

        if success:
            self.info(message)
        else:
            self.error(message)

    def log_security_event(self, event_type: str, details: str):
        """
        Log a security-related event.

        Args:
            event_type: Type of security event (e.g., "FORBIDDEN_PRINTER", "INVALID_TOKEN")
            details: Additional details about the event
        """
        message = f"SECURITY EVENT [{event_type}] - {details}"
        self.warning(message)

    def log_api_request(
        self,
        endpoint: str,
        method: str,
        status_code: int,
        duration_ms: Optional[float] = None
    ):
        """
        Log an API request with standardized format.

        Args:
            endpoint: API endpoint path
            method: HTTP method (GET, POST, etc.)
            status_code: HTTP status code
            duration_ms: Request duration in milliseconds (optional)
        """
        message = f"API Request - {method} {endpoint} - Status: {status_code}"

        if duration_ms is not None:
            message += f" - Duration: {duration_ms:.2f}ms"

        if status_code >= 500:
            self.error(message)
        elif status_code >= 400:
            self.warning(message)
        else:
            self.info(message)

    def log_token_event(self, event_type: str, details: str):
        """
        Log a token-related event.

        Args:
            event_type: Type of token event (e.g., "GENERATED", "VALIDATED", "EXPIRED")
            details: Additional details (tokens will be automatically masked)
        """
        message = f"Token Event [{event_type}] - {details}"
        self.info(message)

    def log_startup(self, host: str, port: int):
        """
        Log service startup information.

        Args:
            host: Server host address
            port: Server port number
        """
        self.info("=" * 60)
        self.info("Secure Print Service Starting")
        self.info(f"Server Address: {host}:{port}")
        self.info("=" * 60)

    def log_shutdown(self):
        """Log service shutdown."""
        self.info("=" * 60)
        self.info("Secure Print Service Shutting Down")
        self.info("=" * 60)


# Singleton instance for global access
logger = PrintLogger()
