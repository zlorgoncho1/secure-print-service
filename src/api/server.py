"""
API Server Module for Secure Print Service.

Provides FastAPI application initialization, dependency injection,
and server startup configuration.
"""

import time
from typing import Awaitable, Callable, Optional
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from src.config import config
from src.logging import logger
from src.token import token_manager
from src.printing import PrinterManager, PrintService


class APIServer:
    """
    FastAPI application server for the Secure Print Service.

    Features:
    - Local-only access (127.0.0.1)
    - Token-based authentication
    - PDF printing with validation
    - Request timing and logging
    - Dependency injection for shared services
    """

    def __init__(
        self,
        printer_manager: Optional[PrinterManager] = None,
        print_service: Optional[PrintService] = None
    ):
        """
        Initialize the API server with FastAPI application.

        Args:
            printer_manager: Optional shared PrinterManager instance. If not
                provided, a new instance is created.
            print_service: Optional shared PrintService instance. If not
                provided, a new instance is created using the printer_manager.
        """
        self.app = FastAPI(
            title="Secure Print Service",
            description="Local PDF printing service with token authentication",
            version=config.get_version(),
            docs_url=None,  # Disable Swagger UI in production
            redoc_url=None,  # Disable ReDoc in production
        )

        # Initialize or reuse shared services
        if printer_manager is not None:
            self.printer_manager = printer_manager
        else:
            self.printer_manager = PrinterManager()

        if print_service is not None:
            self.print_service = print_service
        else:
            self.print_service = PrintService(self.printer_manager)

        # Store services in app.state for dependency injection
        self.app.state.printer_manager = self.printer_manager
        self.app.state.print_service = self.print_service

        # Configure middleware
        self._configure_middleware()

        # Register routes
        self._register_routes()

        logger.info("API Server initialized")

    def _configure_middleware(self):
        """Configure middleware for the application."""
        # CORS middleware (restrict to localhost only)
        # Allow both 127.0.0.1 and localhost origins for frontend compatibility
        # Note: localhost:4200 is for Angular development server
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=[
                "http://127.0.0.1",
                "http://localhost:4200",
                "http://127.0.0.1:4200"
            ],
            allow_credentials=True,
            allow_methods=["GET", "POST"],  # GET for /health, POST for other endpoints
            allow_headers=["*"],
        )

        # Request timing and logging middleware
        @self.app.middleware("http")
        async def log_requests(
            request: Request,
            call_next: Callable[[Request], Awaitable[Response]]
        ):
            """Log all HTTP requests with timing."""
            start_time = time.time()

            # Process request
            response = await call_next(request)

            # Calculate duration
            duration_ms = (time.time() - start_time) * 1000

            # Log request
            logger.log_api_request(
                endpoint=request.url.path,
                method=request.method,
                status_code=response.status_code,
                duration_ms=duration_ms
            )

            return response

    def _register_routes(self):
        """Register API routes from endpoints module."""
        from src.api.endpoints import router
        self.app.include_router(router)

    def get_app(self) -> FastAPI:
        """Get the FastAPI application instance."""
        return self.app


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        FastAPI: Configured application instance
    """
    server = APIServer()
    return server.get_app()


def start_server():
    """
    Start the API server with uvicorn.

    Starts server on 127.0.0.1:8765 (configured via Config).
    Blocks until server is stopped.
    """
    # Log startup
    logger.log_startup(config.SERVER_HOST, config.SERVER_PORT)

    # Create application
    app = create_app()

    # Start uvicorn server
    uvicorn.run(
        app,
        host=config.SERVER_HOST,
        port=config.SERVER_PORT,
        log_level="warning",  # Reduce uvicorn logging (we have our own)
        access_log=False,  # We log via middleware
    )


# Export dependencies for use in endpoints
def get_token_manager():
    """Dependency injection for TokenManager (singleton)."""
    return token_manager


def get_printer_manager(request: Request) -> PrinterManager:
    """Dependency injection for PrinterManager from app.state."""
    return request.app.state.printer_manager


def get_print_service(request: Request) -> PrintService:
    """Dependency injection for PrintService from app.state."""
    return request.app.state.print_service
