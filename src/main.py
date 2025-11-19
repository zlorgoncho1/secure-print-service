"""
Main Application Entry Point for Secure Print Service.

This module initializes and runs the complete secure print service:
- Token management
- Printer management
- Print service
- API server (FastAPI on 127.0.0.1:8765)
- System tray UI

The application runs as a background service with a system tray icon
for user interaction.
"""

import sys
import signal
import threading
import time
from typing import Optional

# Windows-specific imports
try:
    import pywintypes
    WINDOWS_AVAILABLE = True
except ImportError:
    WINDOWS_AVAILABLE = False

from src.config import config
from src.logging import logger
from src.token import token_manager
from src.printing import PrinterManager, PrintService
from src.api.server import APIServer
from src.ui import TrayIcon


# Minimal uvicorn logging configuration that avoids uvicorn.logging.DefaultFormatter.
_UVICORN_LOG_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            # Simple, standard logging format
            "format": "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
    },
    "handlers": {
        "default": {
            "class": "logging.StreamHandler",
            "formatter": "default",
            "stream": "ext://sys.stderr",
        },
    },
    "loggers": {
        "uvicorn": {"handlers": ["default"], "level": "WARNING"},
        "uvicorn.error": {"handlers": ["default"], "level": "WARNING", "propagate": False},
        "uvicorn.access": {"handlers": ["default"], "level": "WARNING", "propagate": False},
    },
}


class SecurePrintApplication:
    """
    Main application controller for Secure Print Service.

    Manages the lifecycle of all services:
    - API server (FastAPI/uvicorn)
    - System tray icon
    - Graceful shutdown handling
    """

    def __init__(self):
        """Initialize the application with all services."""
        logger.info("Initializing Secure Print Application...")

        # Ensure temporary directory exists before any operations
        try:
            config.ensure_temp_dir()
            logger.info(f"Temporary directory ensured: {config.TEMP_DIR}")
        except OSError as e:
            logger.error(f"Failed to create temporary directory: {e}")
            raise

        # Initialize services
        try:
            # Shared PrinterManager and PrintService instances used by both
            # the API server and the tray icon to ensure consistent state.
            self.printer_manager = PrinterManager()
            self.print_service = PrintService(self.printer_manager)
            logger.info("Printing services initialized")
        except Exception as e:
            logger.error(f"Failed to initialize printing services: {e}")
            if WINDOWS_AVAILABLE and isinstance(e, (pywintypes.error, OSError)):
                logger.error("Windows-specific error during printer initialization. "
                           "Check printer access permissions.")
            raise

        # Initialize API server with shared services
        try:
            self.api_server = APIServer(
                printer_manager=self.printer_manager,
                print_service=self.print_service,
            )
            logger.info("API server initialized")
        except Exception as e:
            logger.error(f"Failed to initialize API server: {e}")
            raise

        self.server_thread: Optional[threading.Thread] = None
        self.uvicorn_server: Optional[object] = None  # Store uvicorn server instance

        # Initialize tray icon
        try:
            self.tray_icon = TrayIcon(
                printer_manager=self.printer_manager,
                token_manager=token_manager,
                on_quit=self.shutdown
            )
            logger.info("Tray icon initialized")
        except Exception as e:
            logger.error(f"Failed to initialize tray icon: {e}")
            if WINDOWS_AVAILABLE and isinstance(e, (pywintypes.error, OSError)):
                logger.error("Windows-specific error during tray icon initialization. "
                           "Check system permissions.")
            raise

        # Shutdown flag
        self.shutdown_requested = False

        logger.info("Secure Print Application initialized successfully")

    def start(self):
        """
        Start all services.

        Starts the API server in a background thread and the tray icon
        in the main thread (required by pystray).
        """
        logger.info("Starting Secure Print Application...")

        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        try:
            # Start API server in background thread
            if not self._start_api_server():
                logger.error("Failed to start API server")
                self.shutdown()
                sys.exit(1)

            # Verify server started successfully
            time.sleep(0.5)  # Give server time to start
            if not self.server_thread or not self.server_thread.is_alive():
                logger.error("API server thread did not start correctly")
                self.shutdown()
                sys.exit(1)

            logger.info("API server started successfully")

            # Start tray icon (blocks in main thread)
            logger.info("Starting system tray icon...")
            try:
                self.tray_icon.run_foreground()
                logger.info("Tray icon exited")
            except Exception as e:
                logger.error(f"Failed to start tray icon: {e}")
                if WINDOWS_AVAILABLE and isinstance(e, (pywintypes.error, OSError)):
                    logger.error("Windows-specific error starting tray icon. "
                               "The service will continue without tray icon.")
                else:
                    # Tray icon failure is not critical, continue without it
                    logger.warning("Continuing without tray icon")
                
                # If tray icon fails, keep main thread alive for API server
                while not self.shutdown_requested:
                    time.sleep(1)

            # If we exit the loop, shutdown
            if not self.shutdown_requested:
                self.shutdown()
                sys.exit(0)

        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")
            self.shutdown()
        except Exception as e:
            logger.error(f"Fatal error in application: {e}")
            if WINDOWS_AVAILABLE and isinstance(e, (pywintypes.error, OSError)):
                logger.error("Windows-specific error occurred. Check system permissions and printer access.")
            self.shutdown()
            raise

    def _start_api_server(self) -> bool:
        """
        Start the API server in a background thread.

        Returns:
            True if server started successfully, False otherwise
        """
        import uvicorn

        try:
            logger.log_startup(config.SERVER_HOST, config.SERVER_PORT)

            # Patch uvicorn's default logging config to avoid relying on
            # uvicorn.logging.DefaultFormatter (problematic once packaged).
            try:
                import uvicorn.config as uvicorn_config_module
                uvicorn_config_module.LOGGING_CONFIG = _UVICORN_LOG_CONFIG
            except Exception:
                # If patching fails, continue; uvicorn will fall back to its default
                # logging configuration, which may still work in development.
                pass

            # Get the FastAPI app
            app = self.api_server.get_app()

            # Create uvicorn config. We explicitly pass our minimal
            # logging configuration to avoid uvicorn's default formatter.
            uvicorn_config = uvicorn.Config(
                app,
                host=config.SERVER_HOST,
                port=config.SERVER_PORT,
                log_level="warning",
                access_log=False,
                log_config=_UVICORN_LOG_CONFIG,
            )

            # Create server and store reference for graceful shutdown
            self.uvicorn_server = uvicorn.Server(uvicorn_config)

            # Run server in background thread
            def run_server():
                try:
                    self.uvicorn_server.run()
                except Exception as e:
                    logger.error(f"API server error: {e}")
                    if WINDOWS_AVAILABLE and isinstance(e, (pywintypes.error, OSError)):
                        logger.error(
                            "Windows-specific error in API server. "
                            "Check network permissions and port availability."
                        )

            self.server_thread = threading.Thread(target=run_server, daemon=True)
            self.server_thread.start()

            logger.info("API server thread started")
            return True

        except Exception as e:
            logger.error(f"Failed to start API server: {e}")
            if WINDOWS_AVAILABLE and isinstance(e, (pywintypes.error, OSError)):
                logger.error(
                    "Windows-specific error starting API server. "
                    "Check network permissions."
                )
            return False

    def shutdown(self):
        """
        Gracefully shutdown all services.

        Stops the tray icon and API server, ensuring clean resource cleanup.
        """
        if self.shutdown_requested:
            return  # Already shutting down

        self.shutdown_requested = True
        logger.info("Shutting down Secure Print Application...")

        # Stop API server gracefully
        try:
            if self.uvicorn_server:
                logger.info("Stopping API server...")
                self.uvicorn_server.should_exit = True
                
                # Wait for server thread to finish (with timeout)
                if self.server_thread and self.server_thread.is_alive():
                    self.server_thread.join(timeout=5.0)
                    if self.server_thread.is_alive():
                        logger.warning("API server thread did not stop within timeout")
                    else:
                        logger.info("API server stopped")
        except Exception as e:
            logger.error(f"Error stopping API server: {e}")

        # Stop tray icon
        try:
            if self.tray_icon:
                logger.info("Stopping tray icon...")
                self.tray_icon.stop()
                logger.info("Tray icon stopped")
        except Exception as e:
            logger.error(f"Error stopping tray icon: {e}")

        logger.info("Secure Print Application shutdown complete")

    def _signal_handler(self, signum, frame):
        """Handle OS signals for graceful shutdown."""
        logger.info(f"Received signal {signum}, initiating shutdown...")
        # Ne pas appeler sys.exit() ici car cela cause une exception dans pystray
        # Définir le flag et arrêter le tray icon proprement
        self.shutdown_requested = True
        if self.tray_icon and self.tray_icon.icon:
            self.tray_icon.icon.stop()  # Arrête la boucle pystray proprement


def main():
    """
    Main entry point for the Secure Print Service.

    Creates and starts the application.
    """
    try:
        # Log application startup
        logger.info("=" * 60)
        logger.info("Secure Print Service Starting")
        logger.info("=" * 60)

        # Create and start application
        app = SecurePrintApplication()
        app.start()

    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

