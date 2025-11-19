"""
Configuration module for the Secure Print Service.

All configuration values are hardcoded for security and cannot be modified at runtime.
This ensures consistent behavior and prevents unauthorized configuration changes.
"""

import os
import re
import sys
from typing import List, Optional, Final


class Config:
    """
    Immutable configuration class with security-focused defaults.

    All attributes are class-level constants that cannot be modified.
    This prevents runtime configuration changes that could compromise security.
    """

    # Server Configuration
    SERVER_HOST: Final[str] = "127.0.0.1"  # Localhost only - never expose externally
    SERVER_PORT: Final[int] = 8765  # Default port for the service

    # Storage Configuration
    TEMP_DIR: Final[str] = os.path.join(
        os.environ.get("TEMP", os.path.expanduser("~")),
        "print_service"
    )

    # Security Configuration
    FORBIDDEN_PRINTERS: Final[List[str]] = [
        "Microsoft Print to PDF",
        "PDFCreator",
        "Adobe PDF",
        "XPS Document Writer",
        "Microsoft XPS Document Writer",
        "Foxit Reader PDF Printer",
        "novaPDF",
        "CutePDF Writer",
        "PDF24",
        "doPDF"
    ]

    # Printer name validation: allowed characters only
    # Allows: letters, digits, spaces, hyphens, underscores, parentheses
    # Rejects: quotes, backslashes, pipes, redirections, and other special chars
    PRINTER_NAME_PATTERN: Final[re.Pattern] = re.compile(r'^[a-zA-Z0-9\s\-_()]+$')

    # Patterns to detect virtual printers in driver names or printer names
    # Case-insensitive matching
    FORBIDDEN_PRINTER_PATTERNS: Final[List[str]] = [
        r'pdf',
        r'xps',
        r'fax',
        r'virtual',
        r'writer',
        r'creator',
        r'printer\s*to\s*file',
        r'print\s*to\s*pdf',
        r'print\s*to\s*xps'
    ]

    # File Validation Configuration
    MAX_PDF_SIZE: Final[int] = 50 * 1024 * 1024  # 50 MB in bytes
    ALLOWED_FILE_EXTENSION: Final[str] = ".pdf"

    # Print Options Configuration
    DEFAULT_COPIES: Final[int] = 1  # Number of copies to print
    DEFAULT_ORIENTATION: Final[str] = "portrait"  # "portrait" or "landscape"
    DEFAULT_PAPER_SIZE: Final[str] = "A4"  # Standard paper size
    DEFAULT_COLOR_MODE: Final[str] = "color"  # "color" or "grayscale"
    DEFAULT_PRINT_QUALITY: Final[str] = "normal"  # "draft", "normal", "high"
    SILENT_PRINT: Final[bool] = True  # No popups, silent printing

    # Print Job Configuration
    PRINT_JOB_VERIFICATION_DELAY_SECONDS: Final[float] = 0.5  # Delay before verifying print job
    FILE_DELETE_RETRY_DELAY_SECONDS: Final[float] = 0.5  # Base delay for file deletion retries

    # Temporary File Management
    TEMP_FILE_MAX_AGE_MINUTES: Final[int] = 30  # Maximum age for orphaned temp files before cleanup

    # Logging Configuration
    LOG_FILE: Final[str] = os.path.join(
        os.environ.get("TEMP", os.path.expanduser("~")),
        "print_service",
        "print_service.log"
    )
    LOG_MAX_SIZE: Final[int] = 10 * 1024 * 1024  # 10 MB
    LOG_BACKUP_COUNT: Final[int] = 5
    LOG_FORMAT: Final[str] = "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s"
    LOG_DATE_FORMAT: Final[str] = "%Y-%m-%d %H:%M:%S"

    # Print Backend Configuration
    # BACKENDS:
    # - "raw": send PDF bytes directly to printer via Win32 API (requires
    #   printer/driver support for raw PDF)
    # - "ghostscript": render PDF via embedded Ghostscript binary and
    #   print through the Windows printer driver (recommended for
    #   maximum compatibility while remaining headless).
    PRINT_BACKEND: Final[str] = "ghostscript"

    # Path to Ghostscript console binary (gswin64c.exe or equivalent).
    # In development, this binary is expected at <project_root>/bin/gswin64c.exe.
    # When packaging (PyInstaller), this path can be adjusted to point to the
    # bundled executable location.
    GHOSTSCRIPT_PATH: Final[str] = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "bin",
        "gswin64c.exe"
    )

    # Maximum time (seconds) to wait for Ghostscript to start and
    # submit the print job.
    GHOSTSCRIPT_TIMEOUT_SECONDS: Final[float] = 60.0

    @classmethod
    def ensure_temp_dir(cls) -> None:
        """
        Ensure the temporary directory exists.
        Creates the directory if it doesn't exist.

        Raises:
            OSError: If directory creation fails
        """
        os.makedirs(cls.TEMP_DIR, exist_ok=True)

    @classmethod
    def is_printer_allowed(cls, printer_name: str) -> bool:
        """
        Check if a printer is allowed (not in the forbidden list).

        Args:
            printer_name: Name of the printer to check

        Returns:
            True if printer is allowed, False if forbidden
        """
        return printer_name not in cls.FORBIDDEN_PRINTERS

    @classmethod
    def validate_file_size(cls, file_size: int) -> bool:
        """
        Validate if a file size is within allowed limits.

        Args:
            file_size: Size of the file in bytes

        Returns:
            True if file size is valid, False otherwise
        """
        return 0 < file_size <= cls.MAX_PDF_SIZE

    @classmethod
    def is_printer_name_safe(cls, printer_name: str) -> bool:
        """
        Validate that a printer name contains only safe characters.

        Prevents command injection by rejecting special characters that could
        be used to break command construction.

        Args:
            printer_name: Printer name to validate

        Returns:
            True if printer name is safe, False otherwise
        """
        if not printer_name or not isinstance(printer_name, str):
            return False

        # Check against allowed character pattern
        return bool(cls.PRINTER_NAME_PATTERN.match(printer_name))

    @classmethod
    def is_printer_virtual(cls, printer_name: str, printer_info: Optional[dict] = None) -> bool:
        """
        Detect if a printer is virtual based on name patterns and attributes.

        Uses both hardcoded forbidden list and pattern matching on printer name
        and driver name to detect virtual printers.

        Args:
            printer_name: Name of the printer to check
            printer_info: Optional printer info dict from GetPrinter() API

        Returns:
            True if printer appears to be virtual, False otherwise
        """
        if not printer_name:
            return False

        # Check against hardcoded forbidden list (case-insensitive)
        printer_name_lower = printer_name.lower()
        for forbidden in cls.FORBIDDEN_PRINTERS:
            if printer_name_lower == forbidden.lower():
                return True

        # Check against forbidden patterns (case-insensitive)
        for pattern in cls.FORBIDDEN_PRINTER_PATTERNS:
            if re.search(pattern, printer_name_lower, re.IGNORECASE):
                return True

        # If printer_info is provided, check driver name
        if printer_info:
            driver_name = printer_info.get('pDriverName', '')
            if driver_name:
                driver_name_lower = driver_name.lower()
                for pattern in cls.FORBIDDEN_PRINTER_PATTERNS:
                    if re.search(pattern, driver_name_lower, re.IGNORECASE):
                        return True

        return False

    @classmethod
    def get_version(cls) -> str:
        """
        Read version from VERSION file embedded in executable or project root.

        When running as a PyInstaller executable, the VERSION file is included
        in the temporary extraction directory (sys._MEIPASS).
        When running in development mode, the VERSION file is in the project root.

        Returns:
            str: Version string (e.g., "1.0.0") or "1.0.0" as fallback
        """
        try:
            # Determine base path
            if getattr(sys, 'frozen', False):
                # Running as compiled executable (PyInstaller)
                # VERSION is in sys._MEIPASS (temporary extraction directory)
                base_path = sys._MEIPASS
            else:
                # Running in development mode
                # VERSION is in project root (two levels up from src/config/)
                base_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            
            version_path = os.path.join(base_path, 'VERSION')
            
            if os.path.exists(version_path):
                with open(version_path, 'r', encoding='utf-8') as f:
                    version = f.read().strip()
                    if version:
                        return version
        except Exception:
            # Silently fall back to default version if file cannot be read
            pass
        
        # Fallback to default version
        return "1.0.0"

    def __setattr__(self, name, value):
        """Prevent attribute modification to maintain immutability."""
        raise AttributeError(
            f"Cannot modify configuration attribute '{name}'. "
            "Configuration is immutable for security reasons."
        )


# Singleton instance for global access
config = Config()
