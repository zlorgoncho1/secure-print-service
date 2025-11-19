"""Token Management module for Secure Print Service."""

from .token_manager import TokenManager

# Singleton instance for global access
token_manager = TokenManager()

__all__ = ["TokenManager", "token_manager"]
