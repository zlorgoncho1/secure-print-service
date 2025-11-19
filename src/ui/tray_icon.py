"""
System Tray Icon Module for Secure Print Service.

Provides a system tray icon interface for:
- Viewing connection status
- Selecting physical printers
- Monitoring service state
"""

import threading
import time
from typing import Optional, Callable, List
from PIL import Image, ImageDraw
import pystray
from pystray import MenuItem as Item, Menu

from src.printing import PrinterManager
from src.token import TokenManager
from src.logging import logger


class TrayIcon:
    """
    System tray icon manager for Secure Print Service.

    Features:
    - Displays connection status (connected/disconnected)
    - Allows printer selection from physical printers only
    - Updates dynamically based on token and printer state
    - Thread-safe menu updates
    - No access to PDFs, tokens, or sensitive data

    Security:
    - No PDF access
    - No temporary directory access
    - No manual token generation
    - No sensitive data display
    """

    # Configuration constants
    UPDATE_INTERVAL_SECONDS: float = 3.0  # Interval between status updates
    PRINTER_CACHE_TTL_SECONDS: float = 30.0  # Printer list cache TTL
    STOP_TIMEOUT_SECONDS: float = 5.0  # Timeout for thread join in stop()

    def __init__(
        self,
        printer_manager: PrinterManager,
        token_manager: TokenManager,
        on_quit: Optional[Callable] = None
    ):
        """
        Initialize the system tray icon.

        Args:
            printer_manager: PrinterManager instance for printer operations
            token_manager: TokenManager instance for connection status
            on_quit: Optional callback when user quits via tray icon
        """
        self.printer_manager = printer_manager
        self.token_manager = token_manager
        self.on_quit_callback = on_quit

        self.icon: Optional[pystray.Icon] = None
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.update_lock = threading.Lock()

        # Printer list cache
        self._printer_list_cache: Optional[List[str]] = None
        self._printer_list_cache_time: float = 0.0
        self._printer_list_cache_ttl: float = self.PRINTER_CACHE_TTL_SECONDS

        logger.info("TrayIcon initialized")

    def start(self) -> None:
        """
        Start the system tray icon in a separate thread.

        This method returns immediately; the icon runs in the background.
        """
        if self.running:
            logger.warning("TrayIcon already running")
            return

        self.running = True

        # Create and start icon in separate thread
        self.thread = threading.Thread(target=self._run_icon, daemon=True)
        self.thread.start()

        logger.info("TrayIcon started")

    def run_foreground(self) -> None:
        """
        Run the tray icon in the current (main) thread.
        
        This method blocks until stop() is called. Required for Windows
        compatibility where pystray needs to run in the main thread.
        """
        if self.running:
            logger.warning("TrayIcon already running")
            return

        self.running = True
        logger.info("Starting tray icon in main thread...")
        
        try:
            self._run_icon()
        except Exception as e:
            logger.error(f"Error running tray icon: {e}")
            self.running = False
            raise
        finally:
            logger.info("Tray icon exited")

    def stop(self) -> None:
        """
        Stop the system tray icon and clean up resources.

        This method blocks until the icon is fully stopped.
        """
        if not self.running:
            return

        self.running = False

        if self.icon:
            self.icon.stop()

        if self.thread and threading.current_thread() is not self.thread:
            self.thread.join(timeout=self.STOP_TIMEOUT_SECONDS)
            if self.thread.is_alive():
                logger.warning(
                    f"TrayIcon thread did not stop within {self.STOP_TIMEOUT_SECONDS} seconds"
                )

        logger.info("TrayIcon stopped")

    def _run_icon(self) -> None:
        """
        Run the system tray icon (called in separate thread).

        This method blocks until stop() is called.
        """
        try:
            # Create icon
            icon_image = self._create_icon_image()
            menu = self._create_menu()

            self.icon = pystray.Icon(
                "SecurePrintService",
                icon_image,
                "Secure Print Service",
                menu
            )

            # Set up periodic status updates
            self.icon.run(setup=self._setup_updates)

        except Exception as e:
            logger.error(f"Error running tray icon: {e}")
            self.running = False

    def _setup_updates(self, icon: pystray.Icon) -> None:
        """
        Set up periodic status updates for the icon.

        Args:
            icon: The pystray Icon instance
        """
        # S'assurer que self.icon est défini
        if not self.icon:
            self.icon = icon

        # Rendre l'icône visible conformément à la documentation pystray
        icon.visible = True

        # Update immediately
        self.update_status()

        # Schedule periodic updates
        def update_loop():
            while self.running:
                time.sleep(self.UPDATE_INTERVAL_SECONDS)
                if self.running:
                    self.update_status()

        update_thread = threading.Thread(target=update_loop, daemon=True)
        update_thread.start()

    def update_status(self) -> None:
        """
        Update the icon status (title, tooltip, menu).

        Thread-safe method that can be called from any thread.
        """
        if not self.icon or not self.running:
            return

        with self.update_lock:
            try:
                # Get current status
                is_connected = self.token_manager.has_active_token()
                current_printer = self.printer_manager.get_default_printer()

                # Update tooltip
                if is_connected:
                    status = "Connected"
                else:
                    status = "Not Connected"

                if current_printer:
                    tooltip = f"Secure Print Service - {status}\nPrinter: {current_printer}"
                else:
                    tooltip = f"Secure Print Service - {status}\nNo printer selected"

                self.icon.title = tooltip

                # Update icon image
                icon_image = self._create_icon_image(connected=is_connected)
                self.icon.icon = icon_image

                # Update menu
                self.icon.menu = self._create_menu()

            except Exception as e:
                logger.error(f"Error updating tray icon status: {e}")

    def _create_icon_image(self, connected: bool = False) -> Image.Image:
        """
        Create an icon image based on connection status.

        Args:
            connected: Whether service is connected (has active token)

        Returns:
            PIL Image for the icon
        """
        # Create a simple colored circle
        size = (64, 64)
        image = Image.new('RGB', size, (255, 255, 255))
        draw = ImageDraw.Draw(image)

        # Choose color based on status
        color = (0, 200, 0) if connected else (200, 0, 0)  # Green or Red

        # Draw circle
        margin = 4
        draw.ellipse(
            [margin, margin, size[0] - margin, size[1] - margin],
            fill=color,
            outline=(0, 0, 0),
            width=2
        )

        return image

    def _create_menu(self) -> Menu:
        """
        Create the context menu for the tray icon.

        Returns:
            pystray Menu object
        """
        # Get current status
        is_connected = self.token_manager.has_active_token()
        current_printer = self.printer_manager.get_default_printer()

        menu_items = []

        # Status (non-clickable)
        status_text = "Connected" if is_connected else "Not Connected"
        menu_items.append(Item(f"Status: {status_text}", lambda: None, enabled=False))

        menu_items.append(Menu.SEPARATOR)

        # Printer selection submenu
        printer_submenu = self._create_printer_submenu(current_printer)
        menu_items.append(Item("Select Printer", printer_submenu))

        menu_items.append(Menu.SEPARATOR)

        # Quit option
        menu_items.append(Item("Quit", self._on_quit))

        return Menu(*menu_items)

    def _create_printer_submenu(self, current_printer: Optional[str]) -> Menu:
        """
        Create the printer selection submenu.

        Args:
            current_printer: Currently selected printer name

        Returns:
            pystray Menu for printer selection
        """
        submenu_items = []

        try:
            # Get list of available printers (using cache)
            printers = self._get_cached_printers()

            if not printers:
                # No printers available
                submenu_items.append(
                    Item("No printers available", lambda: None, enabled=False)
                )
            else:
                # Add each printer as a menu item
                for printer in printers:
                    # Check if this is the current printer
                    is_selected = (printer == current_printer)

                    # Create action callback bound to this printer
                    def make_action(printer_name: str):
                        def action(icon, item):
                            self._on_printer_selected(printer_name)
                        return action

                    # Create checked callback bound to selection state
                    def make_checked(selected: bool):
                        def checked(item):
                            return selected
                        return checked

                    submenu_items.append(
                        Item(
                            printer,
                            make_action(printer),
                            checked=make_checked(is_selected)
                        )
                    )

        except Exception as e:
            logger.error(f"Error creating printer submenu: {e}")
            submenu_items.append(
                Item("Error loading printers", lambda: None, enabled=False)
            )

        return Menu(*submenu_items)

    def _get_cached_printers(self) -> List[str]:
        """
        Get the list of printers with caching.

        Returns cached list if still valid, otherwise fetches fresh list
        and updates cache.

        Returns:
            List[str]: List of available printer names
        """
        current_time = time.time()

        # Check if cache is valid
        if (self._printer_list_cache is not None and
            current_time - self._printer_list_cache_time < self._printer_list_cache_ttl):
            return self._printer_list_cache

        # Cache miss or expired - fetch fresh list
        try:
            printers = self.printer_manager.list_printers()
            self._printer_list_cache = printers
            self._printer_list_cache_time = current_time
            return printers
        except Exception as e:
            logger.error(f"Error fetching printer list: {e}")
            # Return empty list on error, or cached list if available
            return self._printer_list_cache or []

    def _invalidate_printer_cache(self) -> None:
        """
        Invalidate the printer list cache.

        Forces a refresh of the printer list on next access.
        """
        self._printer_list_cache = None
        self._printer_list_cache_time = 0.0

    def _on_printer_selected(self, printer_name: str) -> None:
        """
        Handle printer selection from menu.

        Args:
            printer_name: Name of printer to select
        """
        try:
            success = self.printer_manager.set_default_printer(printer_name)

            if success:
                logger.info(f"Printer selected via tray: {printer_name}")
                # Invalidate cache to force refresh
                self._invalidate_printer_cache()
                # Update menu to reflect change
                self.update_status()
            else:
                logger.warning(f"Failed to select printer via tray: {printer_name}")

        except Exception as e:
            logger.error(f"Error selecting printer: {e}")

    def _on_quit(self) -> None:
        """Handle quit action from menu."""
        logger.info("Quit requested from tray icon")

        # Stop the icon
        self.stop()

        # Call user-provided callback if any
        if self.on_quit_callback:
            try:
                self.on_quit_callback()
            except Exception as e:
                logger.error(f"Error in quit callback: {e}")

    def __repr__(self) -> str:
        """String representation of TrayIcon."""
        status = "running" if self.running else "stopped"
        return f"TrayIcon({status})"
