"""
Comprehensive unit tests for the Token Manager module.

Tests cover:
- Token generation and format
- Token validation
- Token invalidation
- Single token enforcement
- Thread safety
- Integration with logging
"""

import sys
import os
import re
import time
import threading
import pytest
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add src to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.token import TokenManager, token_manager


class TestTokenGeneration:
    """Test token generation functionality."""

    def test_generate_token_returns_string(self):
        """Test that generate_token returns a string."""
        tm = TokenManager()
        token = tm.generate_token()
        assert isinstance(token, str)

    def test_generate_token_length(self):
        """Test that generated token has correct length (64 hex chars)."""
        tm = TokenManager()
        token = tm.generate_token()
        assert len(token) == 64

    def test_generate_token_uniqueness(self):
        """Test that successive token generations produce different tokens."""
        tm = TokenManager()
        token1 = tm.generate_token()
        token2 = tm.generate_token()
        assert token1 != token2

    def test_generate_token_invalidates_previous(self):
        """Test that generating a new token invalidates the previous one."""
        tm = TokenManager()
        token1 = tm.generate_token()
        token2 = tm.generate_token()

        # token1 should no longer be valid
        assert not tm.validate_token(token1)
        # token2 should be valid
        assert tm.validate_token(token2)

    def test_generate_token_format(self):
        """Test that generated token is valid hexadecimal."""
        tm = TokenManager()
        token = tm.generate_token()

        # Should be valid hex (only chars 0-9, a-f)
        hex_pattern = re.compile(r'^[0-9a-f]{64}$')
        assert hex_pattern.match(token) is not None

    def test_generate_token_cryptographic_randomness(self):
        """Test that generated tokens appear random (no obvious patterns)."""
        tm = TokenManager()
        tokens = [tm.generate_token() for _ in range(10)]

        # All tokens should be unique
        assert len(set(tokens)) == 10

        # No token should be all zeros or all same character
        for token in tokens:
            assert not all(c == '0' for c in token)
            assert len(set(token)) > 5  # Should have variety of characters


class TestTokenValidation:
    """Test token validation functionality."""

    def test_validate_token_with_active_token(self):
        """Test that validation succeeds with the correct active token."""
        tm = TokenManager()
        token = tm.generate_token()
        assert tm.validate_token(token) is True

    def test_validate_token_with_invalid_token(self):
        """Test that validation fails with an incorrect token."""
        tm = TokenManager()
        tm.generate_token()
        fake_token = "a" * 64
        assert tm.validate_token(fake_token) is False

    def test_validate_token_with_none(self):
        """Test that validation fails with None."""
        tm = TokenManager()
        tm.generate_token()
        assert tm.validate_token(None) is False

    def test_validate_token_with_empty_string(self):
        """Test that validation fails with empty string."""
        tm = TokenManager()
        tm.generate_token()
        assert tm.validate_token("") is False

    def test_validate_token_after_invalidation(self):
        """Test that validation fails after token invalidation."""
        tm = TokenManager()
        token = tm.generate_token()
        tm.invalidate_token()
        assert tm.validate_token(token) is False

    def test_validate_token_case_sensitive(self):
        """Test that token validation is case-sensitive."""
        tm = TokenManager()
        token = tm.generate_token()

        # Lowercase token should work
        assert tm.validate_token(token) is True

        # Uppercase version should fail
        assert tm.validate_token(token.upper()) is False

    def test_validate_token_no_active_token(self):
        """Test that validation fails when no token is active."""
        tm = TokenManager()
        fake_token = "a" * 64
        assert tm.validate_token(fake_token) is False

    def test_validate_token_different_length(self):
        """Test that validation fails for tokens of wrong length."""
        tm = TokenManager()
        tm.generate_token()

        # Too short
        assert tm.validate_token("abc123") is False

        # Too long
        assert tm.validate_token("a" * 100) is False

    def test_validate_token_timing_attack_resistance(self):
        """Test that validation uses constant-time comparison."""
        tm = TokenManager()
        correct_token = tm.generate_token()

        # Create tokens that match at different positions
        wrong_token_start = "a" * 64
        wrong_token_middle = correct_token[:32] + "a" * 32
        wrong_token_end = correct_token[:63] + "a"

        # All should fail (timing should be similar)
        # We can't easily test timing in unit tests, but we verify behavior
        assert tm.validate_token(wrong_token_start) is False
        assert tm.validate_token(wrong_token_middle) is False
        assert tm.validate_token(wrong_token_end) is False


class TestTokenInvalidation:
    """Test token invalidation functionality."""

    def test_invalidate_token_with_active_token(self):
        """Test that invalidate_token clears the active token."""
        tm = TokenManager()
        token = tm.generate_token()
        tm.invalidate_token()

        # Token should no longer be valid
        assert tm.validate_token(token) is False

    def test_invalidate_token_removes_active_token(self):
        """Test that get_active_token returns None after invalidation."""
        tm = TokenManager()
        tm.generate_token()
        tm.invalidate_token()

        assert tm.get_active_token() is None

    def test_invalidate_token_idempotent(self):
        """Test that invalidate_token can be called multiple times."""
        tm = TokenManager()
        tm.generate_token()

        # Should not raise exception when called multiple times
        tm.invalidate_token()
        tm.invalidate_token()
        tm.invalidate_token()

        assert tm.get_active_token() is None

    def test_invalidate_token_when_no_token(self):
        """Test that invalidation works when no token is active."""
        tm = TokenManager()

        # Should not raise exception
        tm.invalidate_token()

        assert tm.get_active_token() is None


class TestGetActiveToken:
    """Test get_active_token functionality."""

    def test_get_active_token_returns_token(self):
        """Test that get_active_token returns the active token."""
        tm = TokenManager()
        token = tm.generate_token()

        assert tm.get_active_token() == token

    def test_get_active_token_returns_none(self):
        """Test that get_active_token returns None when no token is active."""
        tm = TokenManager()
        assert tm.get_active_token() is None

    def test_get_active_token_after_generation(self):
        """Test that get_active_token returns the newly generated token."""
        tm = TokenManager()
        token = tm.generate_token()

        assert tm.get_active_token() == token

    def test_get_active_token_after_invalidation(self):
        """Test that get_active_token returns None after invalidation."""
        tm = TokenManager()
        tm.generate_token()
        tm.invalidate_token()

        assert tm.get_active_token() is None

    def test_get_active_token_immutability(self):
        """Test that get_active_token returns a copy (strings are immutable)."""
        tm = TokenManager()
        token1 = tm.generate_token()
        token2 = tm.get_active_token()

        # Should be equal (same value)
        assert token1 == token2

        # In Python, strings are immutable, so this is safe
        assert token1 is token2 or token1 == token2


class TestTokenUniqueness:
    """Test single token enforcement."""

    def test_only_one_active_token(self):
        """Test that only one token is active at any time."""
        tm = TokenManager()
        token1 = tm.generate_token()
        active_token1 = tm.get_active_token()

        token2 = tm.generate_token()
        active_token2 = tm.get_active_token()

        # Only token2 should be active
        assert active_token2 == token2
        assert active_token2 != token1

    def test_generate_new_token_replaces_old(self):
        """Test that generating a new token replaces the old one."""
        tm = TokenManager()
        token1 = tm.generate_token()
        token2 = tm.generate_token()

        # Only token2 should be active
        assert tm.get_active_token() == token2
        assert tm.validate_token(token2) is True
        assert tm.validate_token(token1) is False

    def test_old_token_invalid_after_new_generation(self):
        """Test that old token becomes invalid after new generation."""
        tm = TokenManager()
        token1 = tm.generate_token()

        # token1 is valid
        assert tm.validate_token(token1) is True

        token2 = tm.generate_token()

        # token1 is no longer valid
        assert tm.validate_token(token1) is False
        # token2 is valid
        assert tm.validate_token(token2) is True

    def test_multiple_generations_only_last_valid(self):
        """Test that after multiple generations, only the last token is valid."""
        tm = TokenManager()
        tokens = [tm.generate_token() for _ in range(5)]

        # Only the last token should be valid
        for token in tokens[:-1]:
            assert tm.validate_token(token) is False

        assert tm.validate_token(tokens[-1]) is True


class TestThreadSafety:
    """Test thread safety of token operations."""

    def test_concurrent_token_generation(self):
        """Test that concurrent token generation is thread-safe."""
        tm = TokenManager()
        tokens = []
        lock = threading.Lock()

        def generate():
            token = tm.generate_token()
            with lock:
                tokens.append(token)

        # Generate tokens concurrently
        threads = [threading.Thread(target=generate) for _ in range(10)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        # Should have 10 tokens
        assert len(tokens) == 10

        # All tokens should be unique
        assert len(set(tokens)) == 10

        # Only the last generated token should be valid
        valid_count = sum(1 for token in tokens if tm.validate_token(token))
        assert valid_count == 1  # Only one should be valid

    def test_concurrent_validation(self):
        """Test that concurrent validation is thread-safe."""
        tm = TokenManager()
        token = tm.generate_token()
        results = []
        lock = threading.Lock()

        def validate():
            result = tm.validate_token(token)
            with lock:
                results.append(result)

        # Validate concurrently
        threads = [threading.Thread(target=validate) for _ in range(10)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        # All validations should succeed
        assert all(results)
        assert len(results) == 10

    def test_concurrent_invalidation(self):
        """Test that concurrent invalidation is thread-safe."""
        tm = TokenManager()
        tm.generate_token()

        def invalidate():
            tm.invalidate_token()

        # Invalidate concurrently
        threads = [threading.Thread(target=invalidate) for _ in range(10)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        # Token should be invalidated
        assert tm.get_active_token() is None

    def test_race_condition_generate_validate(self):
        """Test for race conditions between generate and validate."""
        tm = TokenManager()
        token = tm.generate_token()
        results = []
        lock = threading.Lock()

        def generate_and_validate():
            new_token = tm.generate_token()
            old_valid = tm.validate_token(token)
            new_valid = tm.validate_token(new_token)

            with lock:
                results.append({
                    'old_valid': old_valid,
                    'new_valid': new_valid
                })

        threads = [threading.Thread(target=generate_and_validate) for _ in range(5)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        # Old token should never be valid after concurrent generations
        assert all(not r['old_valid'] for r in results)


class TestTokenManagerIntegration:
    """Test full lifecycle and integration scenarios."""

    def test_full_lifecycle(self):
        """Test complete token lifecycle: generate -> validate -> invalidate."""
        tm = TokenManager()

        # Initially no token
        assert tm.get_active_token() is None

        # Generate token
        token = tm.generate_token()
        assert token is not None
        assert len(token) == 64

        # Validate token
        assert tm.validate_token(token) is True

        # Invalidate token
        tm.invalidate_token()
        assert tm.validate_token(token) is False
        assert tm.get_active_token() is None

    def test_multiple_generations(self):
        """Test multiple successive token generations."""
        tm = TokenManager()
        tokens = []

        for _ in range(5):
            token = tm.generate_token()
            tokens.append(token)

            # Current token should be valid
            assert tm.validate_token(token) is True

            # All previous tokens should be invalid
            for prev_token in tokens[:-1]:
                assert tm.validate_token(prev_token) is False

    def test_validate_after_multiple_generations(self):
        """Test validation after multiple token generations."""
        tm = TokenManager()

        token1 = tm.generate_token()
        assert tm.validate_token(token1) is True

        token2 = tm.generate_token()
        assert tm.validate_token(token1) is False
        assert tm.validate_token(token2) is True

        token3 = tm.generate_token()
        assert tm.validate_token(token1) is False
        assert tm.validate_token(token2) is False
        assert tm.validate_token(token3) is True

    def test_has_active_token(self):
        """Test has_active_token method."""
        tm = TokenManager()

        # Initially no token
        assert tm.has_active_token() is False

        # After generation
        tm.generate_token()
        assert tm.has_active_token() is True

        # After invalidation
        tm.invalidate_token()
        assert tm.has_active_token() is False


class TestTokenManagerSingleton:
    """Test token manager singleton pattern."""

    def test_singleton_instance(self):
        """Test that token_manager is a TokenManager instance."""
        assert isinstance(token_manager, TokenManager)

    def test_singleton_functionality(self):
        """Test that singleton instance works correctly."""
        # Generate token using singleton
        token = token_manager.generate_token()

        # Validate using singleton
        assert token_manager.validate_token(token) is True

        # Invalidate using singleton
        token_manager.invalidate_token()
        assert token_manager.validate_token(token) is False

    def test_singleton_state_persistence(self):
        """Test that token state persists in singleton."""
        # Clear any existing token
        token_manager.invalidate_token()

        # Generate token
        token1 = token_manager.generate_token()

        # Access through singleton should return same token
        assert token_manager.get_active_token() == token1

        # Generate new token
        token2 = token_manager.generate_token()

        # Old token should be invalid
        assert token_manager.validate_token(token1) is False
        assert token_manager.validate_token(token2) is True


class TestTokenManagerRepresentation:
    """Test TokenManager string representation."""

    def test_repr_with_active_token(self):
        """Test __repr__ with active token."""
        tm = TokenManager()
        tm.generate_token()

        repr_str = repr(tm)
        assert "TokenManager" in repr_str
        assert "active token" in repr_str

    def test_repr_without_active_token(self):
        """Test __repr__ without active token."""
        tm = TokenManager()

        repr_str = repr(tm)
        assert "TokenManager" in repr_str
        assert "no active token" in repr_str


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
