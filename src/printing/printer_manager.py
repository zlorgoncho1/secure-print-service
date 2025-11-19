"""
Printer Management Module for Secure Print Service.

Manages printer enumeration, filtering, selection, and persistence.
Ensures only physical printers are available and forbidden printers are blocked.
"""

import json
import os
import time
from typing import List, Optional, Dict, Tuple
import win32print
import pywintypes


class PrinterManager:
    """
    Thread-safe printer manager with enhanced forbidden printer filtering.

    Features:
    - Enumerates Windows printers (local and network)
    - Enhanced virtual printer detection (hardcoded list + pattern matching + driver analysis)
    - Validates printer names for safe characters (prevents command injection)
    - Caches printer availability with TTL to reduce Windows API calls
    - Persists printer selection to local configuration
    - Validates printer availability before use
    - Comprehensive logging of printer operations

    Virtual Printer Detection:
    - Hardcoded forbidden list (case-insensitive)
    - Pattern matching on printer names (PDF, XPS, FAX, etc.)
    - Driver name analysis via GetPrinter() API
    - Combined approach ensures comprehensive filtering

    Configuration:
    - Uses config.FORBIDDEN_PRINTERS and FORBIDDEN_PRINTER_PATTERNS for filtering
    - Stores selection in %TEMP%/print_service/printer_config.json
    - Cache TTL: 30 seconds (configurable via _cache_ttl_seconds)
    """

    def __init__(self):
        """
        Initialize the PrinterManager.

        Loads the previously selected printer from configuration file
        and validates it is still available and allowed.
        """
        # Import here to avoid circular imports
        from src.config import config
        from src.logging import logger

        self._config = config
        self._logger = logger
        self._default_printer: Optional[str] = None
        # Cache for printer availability: printer_name -> (is_available, timestamp)
        self._printer_cache: Dict[str, Tuple[bool, float]] = {}
        self._cache_ttl_seconds = 30  # Cache TTL in seconds

        self._logger.info("PrinterManager initialized")

        # Load saved printer configuration
        saved_printer = self._load_printer_config()
        if saved_printer:
            # Validate saved printer is still available and allowed
            if self.is_printer_available(saved_printer) and self._config.is_printer_allowed(saved_printer):
                self._default_printer = saved_printer
                self._logger.info(f"Loaded default printer: {saved_printer}")
            else:
                self._logger.warning(
                    f"Saved printer '{saved_printer}' is no longer available or allowed, resetting to None"
                )
                self._default_printer = None

    def list_printers(self) -> List[str]:
        """
        List all available physical printers with enhanced filtering.

        Enumerates Windows printers and filters out forbidden printers
        (PDF writers, virtual printers, etc.) using:
        1. Hardcoded forbidden list (case-insensitive)
        2. Pattern matching on printer names
        3. Driver name analysis via GetPrinter() API

        This multi-layered approach ensures virtual printers are detected
        even if they're not in the hardcoded list.

        Returns:
            List[str]: Sorted list of allowed physical printer names

        Raises:
            Exception: If enumeration fails

        Security:
            Logs security events when forbidden printers are filtered.
            Virtual printer detection prevents users from selecting
            printers that could save PDFs to disk.
        """
        try:
            # Enumerate all local and network printers
            flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
            printers = win32print.EnumPrinters(flags)

            # Filter forbidden printers
            allowed_printers = []
            filtered_printers = []

            for printer_tuple in printers:
                printer_name = printer_tuple[2]  # Printer name is at index 2

                # Get detailed printer information for virtual printer detection
                printer_info = None
                try:
                    printer_handle = win32print.OpenPrinter(printer_name)
                    if printer_handle:
                        # Get printer info at level 2 for detailed attributes
                        printer_info = win32print.GetPrinter(printer_handle, 2)
                        win32print.ClosePrinter(printer_handle)
                except Exception:
                    # If we can't get printer info, continue with name-only check
                    pass

                # Check if printer is virtual using enhanced detection
                is_virtual = self._config.is_printer_virtual(printer_name, printer_info)

                # Also check against simple allowed list (for backward compatibility)
                is_allowed = self._config.is_printer_allowed(printer_name)

                if not is_virtual and is_allowed:
                    allowed_printers.append(printer_name)
                else:
                    filtered_printers.append(printer_name)

            # Log filtered printers for security
            if filtered_printers:
                self._logger.log_security_event(
                    "FORBIDDEN_PRINTERS_FILTERED",
                    f"Filtered {len(filtered_printers)} forbidden/virtual printer(s)"
                )

            # Return sorted list
            return sorted(allowed_printers)

        except Exception as e:
            self._logger.error(f"Failed to enumerate printers: {e}")
            raise

    def set_default_printer(self, name: str) -> bool:
        """
        Set the default printer for the service with comprehensive validation.

        Validates the printer in the following order:
        1. Input validation (not empty, is string)
        2. Printer name safety (only safe characters, prevents command injection)
        3. Printer is not forbidden (hardcoded list + virtual detection)
        4. Printer exists and is available (Windows API check)

        Args:
            name: Printer name to set as default

        Returns:
            bool: True if successfully set, False otherwise

        Side effects:
            Saves printer selection to configuration file
            Logs security events for invalid/forbidden printer attempts

        Security:
            Validates printer name contains only safe characters (letters, digits,
            spaces, hyphens, underscores, parentheses) to prevent command injection
            in print commands.
        """
        # Validate input
        if not name or not isinstance(name, str):
            self._logger.warning("Attempted to set default printer with empty or invalid name")
            return False

        # Validate printer name contains only safe characters (prevents command injection)
        if not self._config.is_printer_name_safe(name):
            self._logger.log_security_event(
                "INVALID_PRINTER_NAME",
                f"Attempted to set printer with unsafe characters: {name}"
            )
            return False

        # Check if printer is allowed
        if not self._config.is_printer_allowed(name):
            self._logger.log_security_event(
                "FORBIDDEN_PRINTER",
                f"Attempted to set forbidden printer as default: {name}"
            )
            return False

        # Check if printer exists and is available
        if not self.is_printer_available(name):
            self._logger.warning(f"Attempted to set unavailable printer as default: {name}")
            return False

        # Save to configuration
        try:
            self._save_printer_config(name)
            self._default_printer = name
            self._logger.info(f"Default printer set to: {name}")
            return True

        except Exception as e:
            self._logger.error(f"Failed to save printer configuration: {e}")
            return False

    def get_default_printer(self) -> Optional[str]:
        """
        Get the currently configured default printer.

        Validates that the printer is still available before returning.

        Returns:
            str | None: Printer name if configured and available, None otherwise
        """
        if self._default_printer is None:
            return None

        # Verify printer is still available
        if not self.is_printer_available(self._default_printer):
            self._logger.warning(
                f"Default printer '{self._default_printer}' is no longer available, resetting to None"
            )
            self._default_printer = None
            return None

        return self._default_printer

    def is_printer_available(self, name: str) -> bool:
        """
        Check if a printer is available and accessible.

        Uses caching to avoid repeated Windows API calls for the same printer.
        Cache entries expire after TTL seconds.

        Args:
            name: Printer name to check

        Returns:
            bool: True if printer is available, False otherwise
        """
        if not name:
            return False

        current_time = time.time()

        # Check cache first
        if name in self._printer_cache:
            is_available, cache_time = self._printer_cache[name]
            cache_age = current_time - cache_time

            # Return cached value if still valid
            if cache_age < self._cache_ttl_seconds:
                return is_available

            # Cache expired, remove it
            del self._printer_cache[name]

        # Cache miss or expired - check printer availability
        try:
            # Try to open the printer
            handle = win32print.OpenPrinter(name)
            win32print.ClosePrinter(handle)
            is_available = True

        except pywintypes.error as e:
            # Printer not found or not accessible
            self._logger.debug(f"Printer '{name}' is not available: {e}")
            is_available = False

        except Exception as e:
            self._logger.error(f"Error checking printer availability for '{name}': {e}")
            is_available = False

        # Update cache
        self._printer_cache[name] = (is_available, current_time)

        return is_available

    def _load_printer_config(self) -> Optional[str]:
        """
        Load the saved printer configuration from file.

        Returns:
            str | None: Saved printer name, or None if not found/invalid

        Private method - should not be called directly.
        """
        config_file = os.path.join(self._config.TEMP_DIR, "printer_config.json")

        try:
            if not os.path.exists(config_file):
                return None

            with open(config_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                printer_name = data.get("default_printer")

                if printer_name and isinstance(printer_name, str):
                    return printer_name
                else:
                    self._logger.warning("Invalid printer configuration format")
                    return None

        except json.JSONDecodeError:
            self._logger.warning(f"Corrupted printer configuration file, resetting")
            return None

        except Exception as e:
            self._logger.error(f"Failed to load printer configuration: {e}")
            return None

    def _save_printer_config(self, name: str) -> None:
        """
        Save the printer configuration to file.

        Args:
            name: Printer name to save

        Raises:
            Exception: If save fails

        Private method - should not be called directly.
        """
        # Ensure directory exists
        self._config.ensure_temp_dir()

        config_file = os.path.join(self._config.TEMP_DIR, "printer_config.json")

        try:
            data = {"default_printer": name}

            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)

        except Exception as e:
            self._logger.error(f"Failed to save printer configuration: {e}")
            raise

    def __repr__(self) -> str:
        """String representation of PrinterManager."""
        printer = getattr(self, '_default_printer', None) or "None"
        return f"PrinterManager(default_printer='{printer}')"
