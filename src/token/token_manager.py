"""
Token Management Module for Secure Print Service.

Provides secure token generation, validation, and lifecycle management.
Ensures only one active token exists at any time with thread-safe operations.
"""

import secrets
import threading
from typing import Optional


class TokenManager:
    """
    Thread-safe token manager with single active token enforcement.

    Features:
    - Cryptographically secure token generation using secrets module
    - Single active token policy (new token invalidates previous)
    - Thread-safe operations with locking
    - Comprehensive logging of token events
    - Constant-time token validation to prevent timing attacks

    Token Format:
    - 64 hexadecimal characters (32 bytes of entropy)
    - Generated using secrets.token_hex() for cryptographic security
    """

    def __init__(self):
        """
        Initialize the TokenManager.

        Sets up internal state with no active token and creates
        a lock for thread-safe operations.
        """
        self._active_token: Optional[str] = None
        self._lock = threading.Lock()
        self._token_length = 32  # Will produce 64 hex characters

        # Import logger here to avoid circular imports
        from src.logging import logger
        self._logger = logger

        self._logger.info("TokenManager initialized")

    def generate_token(self) -> str:
        """
        Generate a new cryptographically secure token.

        Automatically invalidates any previously active token.
        Only one token can be active at a time.

        Returns:
            str: A new 64-character hexadecimal token

        Thread-safe: Yes
        Side effects: Invalidates previous token if one exists
        """
        with self._lock:
            # Generate cryptographically secure token
            new_token = secrets.token_hex(self._token_length)

            # Log if we're replacing an existing token
            if self._active_token is not None:
                self._logger.log_token_event(
                    "REPLACED",
                    f"Previous token automatically invalidated by new token generation"
                )

            # Set new active token
            self._active_token = new_token

            # Log successful generation (token will be masked automatically)
            self._logger.log_token_event(
                "GENERATED",
                f"New token generated: {new_token}"
            )

            return new_token

    def validate_token(self, token: str) -> bool:
        """
        Validate if the provided token matches the active token.

        Args:
            token: Token string to validate

        Returns:
            bool: True if token is valid and active, False otherwise

        Thread-safe: Yes
        Security: Uses constant-time comparison to prevent timing attacks
        """
        with self._lock:
            # Check for None or empty token
            if not token:
                self._logger.log_security_event(
                    "INVALID_TOKEN",
                    "Token validation failed: empty or None token provided"
                )
                return False

            # Check if there's an active token
            if self._active_token is None:
                self._logger.log_security_event(
                    "INVALID_TOKEN",
                    "Token validation failed: no active token exists"
                )
                return False

            # Constant-time comparison to prevent timing attacks
            is_valid = secrets.compare_digest(token, self._active_token)

            if not is_valid:
                self._logger.log_security_event(
                    "INVALID_TOKEN",
                    f"Token validation failed: token mismatch"
                )

            return is_valid

    def invalidate_token(self) -> None:
        """
        Invalidate the currently active token.

        After invalidation, no token will be active and all print
        operations will fail until a new token is generated.

        Thread-safe: Yes
        Side effects: Removes active token, prevents further operations
        """
        with self._lock:
            if self._active_token is not None:
                # Log the invalidation (token will be masked)
                self._logger.log_token_event(
                    "INVALIDATED",
                    f"Token invalidated: {self._active_token}"
                )

                # Clear the active token
                self._active_token = None
            else:
                self._logger.warning(
                    "Attempted to invalidate token but no active token exists"
                )

    def get_active_token(self) -> Optional[str]:
        """
        Get the currently active token without modifying it.

        Returns:
            str | None: The active token if one exists, None otherwise

        Thread-safe: Yes
        Note: Does not log to avoid excessive logging on frequent calls
        """
        with self._lock:
            # Return a copy of the token (strings are immutable in Python)
            return self._active_token

    def _is_token_active(self) -> bool:
        """
        Check if an active token exists (internal helper method).

        Returns:
            bool: True if an active token exists, False otherwise

        Thread-safe: Yes (assumes caller holds lock)
        Note: Private method, should only be called while holding _lock
        """
        return self._active_token is not None

    def has_active_token(self) -> bool:
        """
        Check if an active token exists (public method).

        Returns:
            bool: True if an active token exists, False otherwise

        Thread-safe: Yes
        """
        with self._lock:
            return self._is_token_active()

    def __repr__(self) -> str:
        """String representation of TokenManager."""
        has_token = "active token" if self.has_active_token() else "no active token"
        return f"TokenManager({has_token})"
