"""
Comprehensive integration tests for the API module.

Tests cover:
- /sync endpoint (token generation)
- /print endpoint (PDF printing with validation)
- /disconnect endpoint (token invalidation)
- Complete workflows
- Security validations
- Error handling
"""

import sys
import os
import io
from unittest.mock import patch, MagicMock
import pytest
from fastapi.testclient import TestClient
from PyPDF2 import PdfWriter

# Add src to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.api import create_app
from src.token import token_manager


def create_test_pdf() -> bytes:
    """Create a valid PDF for testing."""
    output = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.write(output)
    return output.getvalue()


@pytest.fixture
def client():
    """Create test client for API."""
    app = create_app()
    return TestClient(app)


@pytest.fixture(autouse=True)
def reset_token():
    """Reset token state before each test."""
    token_manager.invalidate_token()
    yield
    token_manager.invalidate_token()


class TestSyncEndpoint:
    """Tests for POST /sync endpoint."""

    def test_sync_generates_token(self, client):
        """Test that /sync generates a new token."""
        response = client.post("/sync")

        assert response.status_code == 200
        data = response.json()

        assert "token" in data
        assert "status" in data
        assert data["status"] == "connected"
        assert len(data["token"]) == 64  # Token should be 64 hex chars

    def test_sync_returns_printer_info(self, client):
        """Test that /sync returns printer information."""
        with patch('src.printing.PrinterManager.get_default_printer', return_value="HP LaserJet"):
            response = client.post("/sync")

            assert response.status_code == 200
            data = response.json()

            assert "printer" in data
            assert data["printer"] == "HP LaserJet"

    def test_sync_returns_none_when_no_printer(self, client):
        """Test that /sync returns None when no printer configured."""
        with patch('src.printing.PrinterManager.get_default_printer', return_value=None):
            response = client.post("/sync")

            assert response.status_code == 200
            data = response.json()

            assert data["printer"] is None

    def test_sync_invalidates_previous_token(self, client):
        """Test that new /sync invalidates previous token."""
        # First sync
        response1 = client.post("/sync")
        token1 = response1.json()["token"]

        # Second sync
        response2 = client.post("/sync")
        token2 = response2.json()["token"]

        assert token1 != token2

        # Token1 should no longer be valid
        assert not token_manager.validate_token(token1)
        assert token_manager.validate_token(token2)


class TestPrintEndpoint:
    """Tests for POST /print endpoint."""

    @patch('src.printing.PrintService.print_pdf', return_value=True)
    @patch('src.printing.PrinterManager.get_default_printer', return_value="HP LaserJet")
    def test_print_success_with_valid_token(self, mock_printer, mock_print, client):
        """Test successful print with valid token."""
        # Get token
        sync_response = client.post("/sync")
        token = sync_response.json()["token"]

        # Create PDF
        pdf_data = create_test_pdf()

        # Print
        response = client.post(
            "/print",
            data={"token": token},
            files={"pdf": ("test.pdf", pdf_data, "application/pdf")}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["success"] is True
        assert "successfully" in data["message"].lower()

    def test_print_rejects_missing_token(self, client):
        """Test that /print rejects request without token."""
        pdf_data = create_test_pdf()

        response = client.post(
            "/print",
            files={"pdf": ("test.pdf", pdf_data, "application/pdf")}
        )

        assert response.status_code == 422  # FastAPI validation error

    def test_print_rejects_invalid_token(self, client):
        """Test that /print rejects invalid token."""
        pdf_data = create_test_pdf()

        response = client.post(
            "/print",
            data={"token": "invalid_token"},
            files={"pdf": ("test.pdf", pdf_data, "application/pdf")}
        )

        assert response.status_code == 401
        assert "invalid" in response.json()["detail"].lower()

    def test_print_rejects_non_pdf_file(self, client):
        """Test that /print rejects non-PDF files."""
        # Get token
        sync_response = client.post("/sync")
        token = sync_response.json()["token"]

        # Try to print text file
        response = client.post(
            "/print",
            data={"token": token},
            files={"pdf": ("test.txt", b"Not a PDF", "text/plain")}
        )

        assert response.status_code == 400
        assert "invalid" in response.json()["detail"].lower()

    def test_print_rejects_oversized_pdf(self, client):
        """Test that /print rejects oversized PDFs."""
        # Get token
        sync_response = client.post("/sync")
        token = sync_response.json()["token"]

        # Create large PDF (larger than 50 MB)
        large_pdf = b"x" * (51 * 1024 * 1024)

        response = client.post(
            "/print",
            data={"token": token},
            files={"pdf": ("test.pdf", large_pdf, "application/pdf")}
        )

        assert response.status_code == 413
        assert "too large" in response.json()["detail"].lower()

    @patch('src.printing.PrinterManager.get_default_printer', return_value=None)
    def test_print_rejects_when_no_printer_configured(self, mock_printer, client):
        """Test that /print rejects when no printer is configured."""
        # Get token
        sync_response = client.post("/sync")
        token = sync_response.json()["token"]

        # Try to print
        pdf_data = create_test_pdf()
        response = client.post(
            "/print",
            data={"token": token},
            files={"pdf": ("test.pdf", pdf_data, "application/pdf")}
        )

        assert response.status_code == 400
        assert "no printer" in response.json()["detail"].lower()

    @patch('src.printing.PrintService.print_pdf', return_value=False)
    @patch('src.printing.PrinterManager.get_default_printer', return_value="HP LaserJet")
    def test_print_fails_when_printing_fails(self, mock_printer, mock_print, client):
        """Test error handling when print service fails."""
        # Get token
        sync_response = client.post("/sync")
        token = sync_response.json()["token"]

        # Try to print
        pdf_data = create_test_pdf()
        response = client.post(
            "/print",
            data={"token": token},
            files={"pdf": ("test.pdf", pdf_data, "application/pdf")}
        )

        assert response.status_code == 500
        assert "failed" in response.json()["detail"].lower()

    def test_print_validates_pdf_structure(self, client):
        """Test that /print validates PDF structure."""
        # Get token
        sync_response = client.post("/sync")
        token = sync_response.json()["token"]

        # Try to print invalid PDF
        invalid_pdf = b"%PDF-1.4\nInvalid content"
        response = client.post(
            "/print",
            data={"token": token},
            files={"pdf": ("test.pdf", invalid_pdf, "application/pdf")}
        )

        assert response.status_code == 400
        assert "invalid" in response.json()["detail"].lower()


class TestDisconnectEndpoint:
    """Tests for POST /disconnect endpoint."""

    def test_disconnect_success_with_valid_token(self, client):
        """Test successful disconnect with valid token."""
        # Get token
        sync_response = client.post("/sync")
        token = sync_response.json()["token"]

        # Disconnect
        response = client.post(
            "/disconnect",
            json={"token": token}
        )

        assert response.status_code == 200
        data = response.json()

        assert data["success"] is True
        assert "successfully" in data["message"].lower()

    def test_disconnect_rejects_invalid_token(self, client):
        """Test that /disconnect rejects invalid token."""
        response = client.post(
            "/disconnect",
            json={"token": "invalid_token"}
        )

        assert response.status_code == 401
        assert "invalid" in response.json()["detail"].lower()

    def test_disconnect_rejects_missing_token(self, client):
        """Test that /disconnect rejects missing token."""
        response = client.post("/disconnect", json={})

        assert response.status_code == 422  # Pydantic validation error

    def test_print_fails_after_disconnect(self, client):
        """Test that print fails after disconnect."""
        # Get token
        sync_response = client.post("/sync")
        token = sync_response.json()["token"]

        # Disconnect
        client.post("/disconnect", json={"token": token})

        # Try to print (should fail)
        pdf_data = create_test_pdf()
        response = client.post(
            "/print",
            data={"token": token},
            files={"pdf": ("test.pdf", pdf_data, "application/pdf")}
        )

        assert response.status_code == 401


class TestCompleteWorkflows:
    """Tests for complete API workflows."""

    @patch('src.printing.PrintService.print_pdf', return_value=True)
    @patch('src.printing.PrinterManager.get_default_printer', return_value="HP LaserJet")
    def test_complete_flow_sync_print_disconnect(self, mock_printer, mock_print, client):
        """Test complete workflow: sync → print → disconnect."""
        # Step 1: Sync
        sync_response = client.post("/sync")
        assert sync_response.status_code == 200
        token = sync_response.json()["token"]

        # Step 2: Print
        pdf_data = create_test_pdf()
        print_response = client.post(
            "/print",
            data={"token": token},
            files={"pdf": ("test.pdf", pdf_data, "application/pdf")}
        )
        assert print_response.status_code == 200

        # Step 3: Disconnect
        disconnect_response = client.post("/disconnect", json={"token": token})
        assert disconnect_response.status_code == 200

    def test_multiple_syncs_invalidate_previous_tokens(self, client):
        """Test that multiple syncs invalidate previous tokens."""
        # First sync
        response1 = client.post("/sync")
        token1 = response1.json()["token"]

        # Second sync
        response2 = client.post("/sync")
        token2 = response2.json()["token"]

        # Third sync
        response3 = client.post("/sync")
        token3 = response3.json()["token"]

        # Only token3 should be valid
        assert not token_manager.validate_token(token1)
        assert not token_manager.validate_token(token2)
        assert token_manager.validate_token(token3)

    def test_new_sync_after_disconnect(self, client):
        """Test that new sync works after disconnect."""
        # First sync
        response1 = client.post("/sync")
        token1 = response1.json()["token"]

        # Disconnect
        client.post("/disconnect", json={"token": token1})

        # New sync should work
        response2 = client.post("/sync")
        assert response2.status_code == 200
        token2 = response2.json()["token"]

        assert token1 != token2
        assert token_manager.validate_token(token2)


class TestHealthEndpoint:
    """Tests for GET /health endpoint."""

    def test_health_check_returns_healthy(self, client):
        """Test that health check returns healthy status."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()

        assert data["status"] == "healthy"
        assert "service" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
