"""
Unit tests for the main application entry point.

Tests cover:
- Application initialization
- Service startup and shutdown
- Error handling
- Signal handling
- Windows-specific error handling
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, call
import sys
import signal
import threading
import time

# Import the application
from src.main import SecurePrintApplication, main


class TestSecurePrintApplication(unittest.TestCase):
    """Test cases for SecurePrintApplication class."""

    def setUp(self):
        """Set up test fixtures."""
        # Mock all dependencies
        self.config_patcher = patch('src.main.config')
        self.logger_patcher = patch('src.main.logger')
        self.token_manager_patcher = patch('src.main.token_manager')
        self.printer_manager_patcher = patch('src.main.PrinterManager')
        self.print_service_patcher = patch('src.main.PrintService')
        self.api_server_patcher = patch('src.main.APIServer')
        self.tray_icon_patcher = patch('src.main.TrayIcon')

        self.mock_config = self.config_patcher.start()
        self.mock_logger = self.logger_patcher.start()
        self.mock_token_manager = self.token_manager_patcher.start()
        self.mock_printer_manager_class = self.printer_manager_patcher.start()
        self.mock_print_service_class = self.print_service_patcher.start()
        self.mock_api_server_class = self.api_server_patcher.start()
        self.mock_tray_icon_class = self.tray_icon_patcher.start()

        # Configure mocks
        self.mock_config.ensure_temp_dir.return_value = None
        self.mock_config.TEMP_DIR = "/tmp/test"
        self.mock_config.SERVER_HOST = "127.0.0.1"
        self.mock_config.SERVER_PORT = 8765

        self.mock_printer_manager = Mock()
        self.mock_printer_manager_class.return_value = self.mock_printer_manager

        self.mock_print_service = Mock()
        self.mock_print_service_class.return_value = self.mock_print_service

        self.mock_api_server = Mock()
        self.mock_api_server.get_app.return_value = Mock()
        self.mock_api_server_class.return_value = self.mock_api_server

        self.mock_tray_icon = Mock()
        self.mock_tray_icon.running = True
        self.mock_tray_icon.start = Mock()
        self.mock_tray_icon.stop = Mock()
        self.mock_tray_icon_class.return_value = self.mock_tray_icon

    def tearDown(self):
        """Clean up after tests."""
        patch.stopall()

    def test_init_success(self):
        """Test successful application initialization."""
        app = SecurePrintApplication()

        # Verify temp directory was ensured
        self.mock_config.ensure_temp_dir.assert_called_once()

        # Verify services were initialized
        self.mock_printer_manager_class.assert_called_once()
        self.mock_print_service_class.assert_called_once_with(self.mock_printer_manager)
        self.mock_api_server_class.assert_called_once()
        self.mock_tray_icon_class.assert_called_once()

        # Verify logger was called
        self.mock_logger.info.assert_called()

    def test_init_temp_dir_error(self):
        """Test initialization failure when temp directory creation fails."""
        self.mock_config.ensure_temp_dir.side_effect = OSError("Permission denied")

        with self.assertRaises(OSError):
            SecurePrintApplication()

        self.mock_config.ensure_temp_dir.assert_called_once()

    def test_init_printer_manager_error(self):
        """Test initialization failure when printer manager fails."""
        self.mock_printer_manager_class.side_effect = Exception("Printer error")

        with self.assertRaises(Exception):
            SecurePrintApplication()

    def test_init_api_server_error(self):
        """Test initialization failure when API server fails."""
        self.mock_api_server_class.side_effect = Exception("API error")

        with self.assertRaises(Exception):
            SecurePrintApplication()

    def test_init_tray_icon_error(self):
        """Test initialization failure when tray icon fails."""
        self.mock_tray_icon_class.side_effect = Exception("Tray error")

        with self.assertRaises(Exception):
            SecurePrintApplication()

    @patch('src.main.time.sleep')
    @patch('src.main.threading.Thread')
    @patch.object(SecurePrintApplication, '_start_api_server')
    @patch('src.main.signal.signal')
    def test_start_success(self, mock_signal, mock_start_api, mock_thread_class, mock_sleep):
        """Test successful application startup."""
        # Mock _start_api_server to return True
        mock_start_api.return_value = True

        app = SecurePrintApplication()

        # Mock thread - must be created and set as alive
        mock_thread = Mock()
        mock_thread.is_alive.return_value = True
        mock_thread_class.return_value = mock_thread
        
        # Set the server_thread attribute to the mock thread
        app.server_thread = mock_thread

        # Mock tray icon to exit immediately
        def non_blocking_start():
            app.shutdown_requested = True

        app.tray_icon.start = Mock(side_effect=non_blocking_start)

        with patch('sys.exit'):  # Prevent actual exit
            app.start()

        # Verify signal handlers were registered
        self.assertEqual(mock_signal.call_count, 2)

        # Verify API server was started
        mock_start_api.assert_called()

    @patch('src.main.time.sleep')
    @patch('src.main.threading.Thread')
    @patch.object(SecurePrintApplication, '_start_api_server')
    def test_start_api_server_failure(self, mock_start_api, mock_thread_class, mock_sleep):
        """Test startup failure when API server fails to start."""
        mock_start_api.return_value = False

        app = SecurePrintApplication()

        with patch('sys.exit') as mock_exit:
            with patch('src.main.signal.signal'):
                app.start()
                mock_exit.assert_called_with(1)

    @patch('src.main.time.sleep')
    @patch('src.main.threading.Thread')
    @patch.object(SecurePrintApplication, '_start_api_server')
    def test_start_tray_icon_failure(self, mock_start_api, mock_thread_class, mock_sleep):
        """Test startup when tray icon fails but continues."""
        mock_start_api.return_value = True

        app = SecurePrintApplication()
        app.tray_icon.start.side_effect = Exception("Tray error")

        # Mock thread
        mock_thread = Mock()
        mock_thread.is_alive.return_value = True
        mock_thread_class.return_value = mock_thread
        app.server_thread = mock_thread

        with patch('src.main.signal.signal'):
            with patch('sys.exit'):  # Prevent actual exit
                # Should continue without tray icon
                app.shutdown_requested = True
                app.start()

                # Verify error was logged
                self.mock_logger.error.assert_called()

    def test_shutdown_success(self):
        """Test successful application shutdown."""
        app = SecurePrintApplication()
        app.uvicorn_server = Mock()
        app.server_thread = Mock()
        app.server_thread.is_alive.return_value = False

        app.shutdown()

        # Verify tray icon was stopped
        app.tray_icon.stop.assert_called_once()
        self.mock_logger.info.assert_called()

    def test_shutdown_already_shutting_down(self):
        """Test shutdown when already shutting down."""
        app = SecurePrintApplication()
        app.shutdown_requested = True

        app.shutdown()

        # Should return early, no calls
        app.tray_icon.stop.assert_not_called()

    def test_shutdown_with_server(self):
        """Test shutdown with uvicorn server."""
        app = SecurePrintApplication()
        app.uvicorn_server = Mock()
        app.server_thread = Mock()
        app.server_thread.is_alive.return_value = True

        app.shutdown()

        # Verify server was stopped
        self.assertTrue(app.uvicorn_server.should_exit)
        app.server_thread.join.assert_called_once()

    def test_signal_handler(self):
        """Test signal handler."""
        app = SecurePrintApplication()

        with patch('sys.exit') as mock_exit:
            app._signal_handler(signal.SIGINT, None)
            mock_exit.assert_called_with(0)

        # Verify shutdown was called
        self.assertTrue(app.shutdown_requested)

    @patch('src.main.SecurePrintApplication')
    @patch('sys.exit')
    def test_main_success(self, mock_exit, mock_app_class):
        """Test main function success."""
        mock_app = Mock()
        mock_app_class.return_value = mock_app

        main()

        mock_app_class.assert_called_once()
        mock_app.start.assert_called_once()

    @patch('src.main.SecurePrintApplication')
    @patch('sys.exit')
    def test_main_exception(self, mock_exit, mock_app_class):
        """Test main function with exception."""
        mock_app_class.side_effect = Exception("Startup error")

        main()

        mock_exit.assert_called_with(1)

    @patch('src.main.WINDOWS_AVAILABLE', True)
    def test_windows_error_handling(self):
        """Test Windows-specific error handling."""
        import pywintypes

        # Create a real pywintypes error
        error = pywintypes.error("Windows error", 0, None)
        self.mock_printer_manager_class.side_effect = error

        with self.assertRaises(pywintypes.error):
            SecurePrintApplication()

        # Verify Windows-specific error message was logged
        # Check that error was called with Windows-related message
        error_calls = self.mock_logger.error.call_args_list
        windows_errors = [str(call) for call in error_calls if 'Windows' in str(call)]
        self.assertTrue(len(windows_errors) > 0)

    def test_no_windows_available(self):
        """Test behavior when Windows modules are not available."""
        with patch('src.main.WINDOWS_AVAILABLE', False):
            # Should work normally without Windows-specific handling
            app = SecurePrintApplication()
            self.assertIsNotNone(app)

    @patch('src.main.time.sleep')
    @patch('src.main.threading.Thread')
    @patch.object(SecurePrintApplication, '_start_api_server')
    def test_server_thread_verification(self, mock_start_api, mock_thread_class, mock_sleep):
        """Test that server thread is verified after startup."""
        mock_start_api.return_value = True

        app = SecurePrintApplication()

        # Mock thread that doesn't start (is_alive returns False)
        mock_thread = Mock()
        mock_thread.is_alive.return_value = False
        mock_thread_class.return_value = mock_thread

        with patch('sys.exit') as mock_exit:
            with patch('src.main.signal.signal'):
                app.start()
                # Should exit because thread is not alive
                mock_exit.assert_called_with(1)


class TestMainIntegration(unittest.TestCase):
    """Integration tests for main module (with minimal mocking)."""

    @patch('src.main.config')
    @patch('src.main.logger')
    def test_temp_dir_creation(self, mock_logger, mock_config):
        """Test that temp directory is created on initialization."""
        mock_config.ensure_temp_dir.return_value = None
        mock_config.TEMP_DIR = "/tmp/test"

        with patch('src.main.PrinterManager'), \
             patch('src.main.PrintService'), \
             patch('src.main.APIServer'), \
             patch('src.main.TrayIcon'):

            app = SecurePrintApplication()
            mock_config.ensure_temp_dir.assert_called_once()


if __name__ == '__main__':
    unittest.main()

