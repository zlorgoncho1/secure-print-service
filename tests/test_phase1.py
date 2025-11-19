"""
Phase 1 Validation Tests

Tests for basic setup, configuration, and logging modules.
"""

import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")

    try:
        from src.config import Config, config
        print("  [OK] Config module imported")
    except ImportError as e:
        print(f"  [FAIL] Config module import failed: {e}")
        return False

    try:
        from src.logging import PrintLogger, logger
        print("  [OK] Logging module imported")
    except ImportError as e:
        print(f"  [FAIL] Logging module import failed: {e}")
        return False

    return True


def test_config_values():
    """Test that configuration values are correctly set."""
    print("\nTesting configuration values...")

    from src.config import config

    # Test server configuration
    assert config.SERVER_HOST == "127.0.0.1", "SERVER_HOST should be 127.0.0.1"
    print(f"  [OK] SERVER_HOST = {config.SERVER_HOST}")

    assert config.SERVER_PORT == 8765, "SERVER_PORT should be 8765"
    print(f"  [OK] SERVER_PORT = {config.SERVER_PORT}")

    # Test forbidden printers
    assert len(config.FORBIDDEN_PRINTERS) > 0, "FORBIDDEN_PRINTERS should not be empty"
    print(f"  [OK] FORBIDDEN_PRINTERS contains {len(config.FORBIDDEN_PRINTERS)} entries")

    # Test file size limit
    assert config.MAX_PDF_SIZE == 50 * 1024 * 1024, "MAX_PDF_SIZE should be 50 MB"
    print(f"  [OK] MAX_PDF_SIZE = {config.MAX_PDF_SIZE} bytes")

    return True


def test_config_immutability():
    """Test that configuration cannot be modified."""
    print("\nTesting configuration immutability...")

    from src.config import config

    try:
        config.SERVER_PORT = 9999
        print("  [FAIL] Configuration was modified (should be immutable)")
        return False
    except AttributeError:
        print("  [OK] Configuration is immutable")
        return True


def test_config_methods():
    """Test configuration helper methods."""
    print("\nTesting configuration methods...")

    from src.config import Config

    # Test printer validation
    assert not Config.is_printer_allowed("Microsoft Print to PDF"), \
        "Virtual PDF printer should be forbidden"
    print("  [OK] is_printer_allowed() correctly blocks virtual printers")

    assert Config.is_printer_allowed("HP LaserJet"), \
        "Physical printer should be allowed"
    print("  [OK] is_printer_allowed() correctly allows physical printers")

    # Test file size validation
    assert Config.validate_file_size(1024), "Small file should be valid"
    assert not Config.validate_file_size(100 * 1024 * 1024), "Large file should be invalid"
    assert not Config.validate_file_size(0), "Zero-size file should be invalid"
    print("  [OK] validate_file_size() works correctly")

    return True


def test_logger_initialization():
    """Test that logger initializes correctly."""
    print("\nTesting logger initialization...")

    from src.logging import logger

    assert logger is not None, "Logger should be initialized"
    print("  [OK] Logger singleton exists")

    assert logger.logger is not None, "Logger should have internal logger"
    print("  [OK] Logger has internal logging instance")

    return True


def test_logger_masking():
    """Test that logger masks sensitive data."""
    print("\nTesting logger sensitive data masking...")

    from src.logging import PrintLogger

    test_logger = PrintLogger(name="test_logger")

    # Test token masking
    masked = test_logger._mask_sensitive_data("Token: abc123def456789012345678901234567890")
    assert "***TOKEN***" in masked, "Token should be masked"
    assert "abc123" not in masked, "Original token should not be in output"
    print("  [OK] Tokens are masked correctly")

    # Test path masking
    masked = test_logger._mask_sensitive_data("File: C:\\Users\\Test\\document.pdf")
    assert "***PATH***" in masked, "Path should be masked"
    assert "document.pdf" in masked, "Filename should be preserved"
    print("  [OK] Paths are masked correctly")

    return True


def test_logger_methods():
    """Test specialized logger methods."""
    print("\nTesting logger specialized methods...")

    from src.logging import PrintLogger

    test_logger = PrintLogger(name="test_logger")

    # Test print attempt logging
    try:
        test_logger.log_print_attempt("Test Printer", True, "test.pdf")
        print("  [OK] log_print_attempt() works")
    except Exception as e:
        print(f"  [FAIL] log_print_attempt() failed: {e}")
        return False

    # Test security event logging
    try:
        test_logger.log_security_event("TEST_EVENT", "Test details")
        print("  [OK] log_security_event() works")
    except Exception as e:
        print(f"  [FAIL] log_security_event() failed: {e}")
        return False

    # Test API request logging
    try:
        test_logger.log_api_request("/test", "GET", 200, 15.5)
        print("  [OK] log_api_request() works")
    except Exception as e:
        print(f"  [FAIL] log_api_request() failed: {e}")
        return False

    return True


def test_directory_structure():
    """Test that all required directories exist."""
    print("\nTesting directory structure...")

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    required_dirs = [
        'src',
        'src/api',
        'src/token',
        'src/printing',
        'src/config',
        'src/logging',
        'src/ui',
        'tests',
        'build'
    ]

    all_exist = True
    for dir_path in required_dirs:
        full_path = os.path.join(base_dir, dir_path)
        if os.path.exists(full_path):
            print(f"  [OK] {dir_path}")
        else:
            print(f"  [FAIL] {dir_path} does not exist")
            all_exist = False

    return all_exist


def main():
    """Run all Phase 1 validation tests."""
    print("=" * 60)
    print("Phase 1 Validation Tests")
    print("=" * 60)

    tests = [
        ("Import Tests", test_imports),
        ("Configuration Values", test_config_values),
        ("Configuration Immutability", test_config_immutability),
        ("Configuration Methods", test_config_methods),
        ("Logger Initialization", test_logger_initialization),
        ("Logger Masking", test_logger_masking),
        ("Logger Methods", test_logger_methods),
        ("Directory Structure", test_directory_structure),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n[ERROR] {test_name} raised exception: {e}")
            results.append((test_name, False))

    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"{status}: {test_name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n[SUCCESS] Phase 1 validation complete!")
        return 0
    else:
        print("\n[FAILURE] Some tests failed. Please review the output above.")
        return 1


if __name__ == "__main__":
    exit(main())
