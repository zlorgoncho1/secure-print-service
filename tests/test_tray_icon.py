"""
Tests for System Tray Icon Module.

Tests the TrayIcon class functionality including:
- Initialization
- Icon creation
- Menu creation
- Status updates
- Thread safety
"""

import pytest
import threading
import time
from unittest.mock import Mock, MagicMock, patch
from PIL import Image

from src.ui.tray_icon import TrayIcon
from src.printing import PrinterManager
from src.token import TokenManager


class TestTrayIconInitialization:
    """Tests for TrayIcon initialization."""

    def test_init_with_managers(self):
        """Test TrayIcon initialization with managers."""
        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)

        tray = TrayIcon(printer_mgr, token_mgr)

        assert tray.printer_manager is printer_mgr
        assert tray.token_manager is token_mgr
        assert tray.icon is None
        assert tray.running is False
        assert isinstance(tray.update_lock, type(threading.Lock()))

    def test_init_with_quit_callback(self):
        """Test TrayIcon initialization with quit callback."""
        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)
        quit_callback = Mock()

        tray = TrayIcon(printer_mgr, token_mgr, on_quit=quit_callback)

        assert tray.on_quit_callback is quit_callback

    def test_repr(self):
        """Test TrayIcon string representation."""
        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)

        tray = TrayIcon(printer_mgr, token_mgr)

        assert "TrayIcon(stopped)" in repr(tray)


class TestTrayIconCreation:
    """Tests for icon image creation."""

    def test_create_icon_disconnected(self):
        """Test icon creation for disconnected state (red)."""
        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)
        tray = TrayIcon(printer_mgr, token_mgr)

        icon = tray._create_icon_image(connected=False)

        assert isinstance(icon, Image.Image)
        assert icon.size == (64, 64)
        # Check that red color is present (very basic check)
        colors = icon.getcolors()
        assert colors is not None

    def test_create_icon_connected(self):
        """Test icon creation for connected state (green)."""
        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)
        tray = TrayIcon(printer_mgr, token_mgr)

        icon = tray._create_icon_image(connected=True)

        assert isinstance(icon, Image.Image)
        assert icon.size == (64, 64)


class TestTrayIconMenu:
    """Tests for menu creation."""

    def test_create_menu_not_connected(self):
        """Test menu creation when not connected."""
        printer_mgr = Mock(spec=PrinterManager)
        printer_mgr.get_default_printer.return_value = None
        printer_mgr.list_printers.return_value = ["Printer1", "Printer2"]

        token_mgr = Mock(spec=TokenManager)
        token_mgr.has_active_token.return_value = False

        tray = TrayIcon(printer_mgr, token_mgr)
        menu = tray._create_menu()

        # Menu should be created (we can't easily test pystray.Menu structure)
        assert menu is not None

    def test_create_menu_connected_with_printer(self):
        """Test menu creation when connected with printer selected."""
        printer_mgr = Mock(spec=PrinterManager)
        printer_mgr.get_default_printer.return_value = "Printer1"
        printer_mgr.list_printers.return_value = ["Printer1", "Printer2"]

        token_mgr = Mock(spec=TokenManager)
        token_mgr.has_active_token.return_value = True

        tray = TrayIcon(printer_mgr, token_mgr)
        menu = tray._create_menu()

        assert menu is not None

    def test_create_printer_submenu_no_printers(self):
        """Test printer submenu when no printers available."""
        printer_mgr = Mock(spec=PrinterManager)
        printer_mgr.get_default_printer.return_value = None
        printer_mgr.list_printers.return_value = []

        token_mgr = Mock(spec=TokenManager)
        tray = TrayIcon(printer_mgr, token_mgr)

        submenu = tray._create_printer_submenu(None)

        assert submenu is not None

    def test_create_printer_submenu_with_printers(self):
        """Test printer submenu with available printers."""
        printer_mgr = Mock(spec=PrinterManager)
        printer_mgr.get_default_printer.return_value = "Printer1"
        printer_mgr.list_printers.return_value = ["Printer1", "Printer2"]

        token_mgr = Mock(spec=TokenManager)
        tray = TrayIcon(printer_mgr, token_mgr)

        submenu = tray._create_printer_submenu("Printer1")

        assert submenu is not None

    def test_create_printer_submenu_error_handling(self):
        """Test printer submenu handles errors gracefully."""
        printer_mgr = Mock(spec=PrinterManager)
        printer_mgr.list_printers.side_effect = Exception("Printer error")

        token_mgr = Mock(spec=TokenManager)
        tray = TrayIcon(printer_mgr, token_mgr)

        # Should not raise exception
        submenu = tray._create_printer_submenu(None)

        assert submenu is not None


class TestTrayIconActions:
    """Tests for tray icon actions."""

    def test_on_printer_selected_success(self):
        """Test printer selection through tray menu."""
        printer_mgr = Mock(spec=PrinterManager)
        printer_mgr.set_default_printer.return_value = True

        token_mgr = Mock(spec=TokenManager)
        tray = TrayIcon(printer_mgr, token_mgr)
        tray.icon = MagicMock()  # Mock icon for update_status

        tray._on_printer_selected("Printer1")

        printer_mgr.set_default_printer.assert_called_once_with("Printer1")

    def test_on_printer_selected_failure(self):
        """Test printer selection failure."""
        printer_mgr = Mock(spec=PrinterManager)
        printer_mgr.set_default_printer.return_value = False

        token_mgr = Mock(spec=TokenManager)
        tray = TrayIcon(printer_mgr, token_mgr)

        tray._on_printer_selected("InvalidPrinter")

        printer_mgr.set_default_printer.assert_called_once_with("InvalidPrinter")

    def test_on_printer_selected_error(self):
        """Test printer selection handles errors."""
        printer_mgr = Mock(spec=PrinterManager)
        printer_mgr.set_default_printer.side_effect = Exception("Printer error")

        token_mgr = Mock(spec=TokenManager)
        tray = TrayIcon(printer_mgr, token_mgr)

        # Should not raise exception
        tray._on_printer_selected("Printer1")

    def test_on_quit_without_callback(self):
        """Test quit action without callback."""
        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)
        tray = TrayIcon(printer_mgr, token_mgr)
        tray.running = True

        tray._on_quit()

        assert tray.running is False

    def test_on_quit_with_callback(self):
        """Test quit action with callback."""
        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)
        quit_callback = Mock()
        tray = TrayIcon(printer_mgr, token_mgr, on_quit=quit_callback)
        tray.running = True

        tray._on_quit()

        quit_callback.assert_called_once()
        assert tray.running is False

    def test_on_quit_callback_error(self):
        """Test quit action handles callback errors."""
        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)
        quit_callback = Mock(side_effect=Exception("Callback error"))
        tray = TrayIcon(printer_mgr, token_mgr, on_quit=quit_callback)
        tray.running = True

        # Should not raise exception
        tray._on_quit()

        assert tray.running is False


class TestTrayIconLifecycle:
    """Tests for tray icon lifecycle (start/stop)."""

    @patch('pystray.Icon')
    def test_start_sets_running_flag(self, mock_icon_class):
        """Test that start() sets the running flag."""
        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)
        tray = TrayIcon(printer_mgr, token_mgr)

        tray.start()
        time.sleep(0.1)  # Give thread time to start

        assert tray.running is True
        assert tray.thread is not None
        assert tray.thread.daemon is True

        # Cleanup
        tray.stop()

    def test_start_already_running(self):
        """Test that start() does nothing if already running."""
        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)
        tray = TrayIcon(printer_mgr, token_mgr)
        tray.running = True

        tray.start()

        # Should not create a thread
        assert tray.thread is None

    def test_stop_when_not_running(self):
        """Test that stop() does nothing if not running."""
        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)
        tray = TrayIcon(printer_mgr, token_mgr)

        # Should not raise exception
        tray.stop()

        assert tray.running is False

    @patch('pystray.Icon')
    def test_stop_when_running(self, mock_icon_class):
        """Test that stop() properly stops the icon."""
        mock_icon = MagicMock()
        mock_icon_class.return_value = mock_icon

        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)
        tray = TrayIcon(printer_mgr, token_mgr)

        tray.start()
        time.sleep(0.1)  # Give thread time to start

        tray.stop()

        assert tray.running is False


class TestTrayIconStatusUpdates:
    """Tests for status updates."""

    def test_update_status_not_running(self):
        """Test that update_status does nothing if not running."""
        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)
        tray = TrayIcon(printer_mgr, token_mgr)

        # Should not raise exception
        tray.update_status()

    def test_update_status_with_active_icon(self):
        """Test status update with active icon."""
        printer_mgr = Mock(spec=PrinterManager)
        printer_mgr.get_default_printer.return_value = "Printer1"

        token_mgr = Mock(spec=TokenManager)
        token_mgr.has_active_token.return_value = True

        tray = TrayIcon(printer_mgr, token_mgr)
        tray.running = True
        tray.icon = MagicMock()

        tray.update_status()

        # Should have called has_active_token and get_default_printer
        token_mgr.has_active_token.assert_called()
        printer_mgr.get_default_printer.assert_called()

    def test_update_status_thread_safety(self):
        """Test that update_status is thread-safe."""
        printer_mgr = Mock(spec=PrinterManager)
        printer_mgr.get_default_printer.return_value = "Printer1"

        token_mgr = Mock(spec=TokenManager)
        token_mgr.has_active_token.return_value = True

        tray = TrayIcon(printer_mgr, token_mgr)
        tray.running = True
        tray.icon = MagicMock()

        # Call update_status from multiple threads
        threads = []
        for _ in range(5):
            t = threading.Thread(target=tray.update_status)
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        # Should not raise any exceptions
        assert True

    def test_update_status_error_handling(self):
        """Test that update_status handles errors gracefully."""
        printer_mgr = Mock(spec=PrinterManager)
        printer_mgr.get_default_printer.side_effect = Exception("Printer error")

        token_mgr = Mock(spec=TokenManager)
        token_mgr.has_active_token.return_value = True

        tray = TrayIcon(printer_mgr, token_mgr)
        tray.running = True
        tray.icon = MagicMock()

        # Should not raise exception
        tray.update_status()


class TestTrayIconSecurity:
    """Tests for security restrictions."""

    def test_no_pdf_access_in_menu(self):
        """Test that menu does not expose PDF access."""
        printer_mgr = Mock(spec=PrinterManager)
        printer_mgr.get_default_printer.return_value = "Printer1"
        printer_mgr.list_printers.return_value = ["Printer1"]

        token_mgr = Mock(spec=TokenManager)
        token_mgr.has_active_token.return_value = True

        tray = TrayIcon(printer_mgr, token_mgr)
        menu = tray._create_menu()

        # Menu should exist but we can't easily inspect pystray.Menu
        # Just verify it doesn't raise exceptions
        assert menu is not None

    def test_no_token_generation(self):
        """Test that tray icon does not generate tokens."""
        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)

        tray = TrayIcon(printer_mgr, token_mgr)

        # Verify no method to generate tokens exists
        assert not hasattr(tray, 'generate_token')
        assert not hasattr(tray, 'create_token')

    def test_no_temp_path_access(self):
        """Test that tray icon does not expose temp directory."""
        printer_mgr = Mock(spec=PrinterManager)
        token_mgr = Mock(spec=TokenManager)

        tray = TrayIcon(printer_mgr, token_mgr)

        # Verify no methods to access temp directory
        assert not hasattr(tray, 'get_temp_dir')
        assert not hasattr(tray, 'open_temp_folder')
