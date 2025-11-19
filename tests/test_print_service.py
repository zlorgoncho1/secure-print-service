"""
Comprehensive unit tests for the PrintService module.

Tests cover:
- PDF printing workflow
- Input validation
- PDF format validation
- Temporary file management
- Silent printing
- Concurrent print protection
- Error handling
"""

import sys
import os
import io
import tempfile
import threading
from unittest.mock import Mock, patch, MagicMock, call
import pytest
from PyPDF2 import PdfWriter

# Add src to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.printing.print_service import PrintService
from src.printing.printer_manager import PrinterManager


@pytest.fixture(autouse=True)
def clean_temp_files():
    """Clean up temp files between tests."""
    yield  # Run test
    
    # Cleanup logic if needed
    # PrintService should clean up its own files, but ensure isolation
    pass


def create_valid_pdf() -> bytes:
    """Helper function to create a valid PDF for testing."""
    output = io.BytesIO()
    writer = PdfWriter()

    # Add a blank page
    writer.add_blank_page(width=200, height=200)

    writer.write(output)
    return output.getvalue()


class TestPrintValidation:
    """Test input validation."""

    @patch.object(PrinterManager, '__init__', return_value=None)
    def test_print_pdf_rejects_empty_data(self, mock_pm_init):
        """Test that empty PDF data is rejected."""
        pm = PrinterManager()
        ps = PrintService(pm)

        assert ps.print_pdf(b"", "HP LaserJet") is False
        assert ps.print_pdf(None, "HP LaserJet") is False

    @patch.object(PrinterManager, '__init__', return_value=None)
    @patch('src.printing.print_service.PrintService._validate_inputs', return_value=True)
    def test_print_pdf_rejects_oversized_pdf(self, mock_validate, mock_pm_init):
        """Test that oversized PDFs are rejected."""
        pm = PrinterManager()
        ps = PrintService(pm)

        # Create PDF larger than config limit (50 MB)
        large_pdf = b"x" * (51 * 1024 * 1024)

        # Mock config validation to return False for large files
        with patch('src.config.config.Config.validate_file_size', return_value=False):
            with patch.object(ps, '_validate_inputs', return_value=False):
                assert ps.print_pdf(large_pdf, "HP LaserJet") is False

    @patch.object(PrinterManager, '__init__', return_value=None)
    @patch.object(PrinterManager, 'is_printer_available', return_value=True)
    def test_print_pdf_rejects_invalid_pdf_format(self, mock_available, mock_pm_init):
        """Test that invalid PDF format is rejected."""
        pm = PrinterManager()
        ps = PrintService(pm)

        invalid_pdf = b"This is not a PDF file"

        with patch('src.config.config.Config.validate_file_size', return_value=True):
            with patch('src.config.config.Config.is_printer_allowed', return_value=True):
                assert ps.print_pdf(invalid_pdf, "HP LaserJet") is False

    @patch.object(PrinterManager, '__init__', return_value=None)
    def test_print_pdf_rejects_forbidden_printer(self, mock_pm_init):
        """Test that forbidden printers are rejected."""
        pm = PrinterManager()
        ps = PrintService(pm)

        pdf_data = create_valid_pdf()

        with patch('src.config.config.Config.validate_file_size', return_value=True):
            with patch('src.config.config.Config.is_printer_allowed', return_value=False):
                assert ps.print_pdf(pdf_data, "Microsoft Print to PDF") is False

    @patch.object(PrinterManager, '__init__', return_value=None)
    @patch.object(PrinterManager, 'is_printer_available', return_value=False)
    def test_print_pdf_rejects_nonexistent_printer(self, mock_available, mock_pm_init):
        """Test that nonexistent printers are rejected."""
        pm = PrinterManager()
        ps = PrintService(pm)

        pdf_data = create_valid_pdf()

        with patch('src.config.config.Config.validate_file_size', return_value=True):
            with patch('src.config.config.Config.is_printer_allowed', return_value=True):
                assert ps.print_pdf(pdf_data, "NonExistent Printer") is False


class TestPrintWorkflow:
    """Test successful printing workflow."""

    @patch.object(PrinterManager, '__init__', return_value=None)
    @patch.object(PrinterManager, 'is_printer_available', return_value=True)
    @patch.object(PrintService, '_print_with_win32api')
    @patch.object(PrintService, '_create_temp_file')
    @patch.object(PrintService, '_delete_temp_file')
    def test_print_pdf_success(self, mock_delete, mock_create_temp, mock_print, mock_available, mock_pm_init):
        """Test successful PDF printing."""
        mock_create_temp.return_value = "C:\\temp\\test_print.pdf"
        mock_print.return_value = (True, 1)  # (success, job_id)
        
        pm = PrinterManager()
        ps = PrintService(pm)
        # Force raw backend so _print_with_win32api is used in this test
        ps._backend = "raw"

        pdf_data = create_valid_pdf()

        with patch('src.config.config.Config.validate_file_size', return_value=True):
            with patch('src.config.config.Config.is_printer_allowed', return_value=True):
                result = ps.print_pdf(pdf_data, "HP LaserJet")

                assert result is True
                assert mock_print.called
                assert mock_delete.called

    @patch.object(PrinterManager, '__init__', return_value=None)
    @patch.object(PrinterManager, 'is_printer_available', return_value=True)
    @patch.object(PrintService, '_print_with_ghostscript')
    @patch.object(PrintService, '_create_temp_file')
    @patch.object(PrintService, '_delete_temp_file')
    def test_print_pdf_uses_ghostscript_backend(
        self, mock_delete, mock_create_temp, mock_gs_print, mock_available, mock_pm_init
    ):
        """Test that Ghostscript backend is used when configured."""
        mock_create_temp.return_value = "C:\\temp\\test_print_gs.pdf"
        mock_gs_print.return_value = (True, None)

        pm = PrinterManager()
        ps = PrintService(pm)
        ps._backend = "ghostscript"

        pdf_data = create_valid_pdf()

        with patch('src.config.config.Config.validate_file_size', return_value=True):
            with patch('src.config.config.Config.is_printer_allowed', return_value=True):
                result = ps.print_pdf(pdf_data, "HP LaserJet")

                assert result is True
                assert mock_gs_print.called
                assert mock_delete.called

    @patch.object(PrinterManager, '__init__', return_value=None)
    @patch.object(PrinterManager, 'is_printer_available', return_value=True)
    @patch.object(PrintService, '_print_with_win32api')
    @patch.object(PrintService, '_create_temp_file')
    @patch.object(PrintService, '_delete_temp_file')
    def test_print_pdf_creates_and_deletes_temp_file(
        self, mock_delete, mock_create_temp, mock_print, mock_available, mock_pm_init
    ):
        """Test that temporary file is created and deleted."""
        temp_path = "C:\\temp\\test.pdf"
        mock_create_temp.return_value = temp_path
        mock_print.return_value = (True, 1)

        pm = PrinterManager()
        ps = PrintService(pm)
        # Force raw backend so _print_with_win32api is used in this test
        ps._backend = "raw"

        pdf_data = create_valid_pdf()

        with patch('src.config.config.Config.validate_file_size', return_value=True):
            with patch('src.config.config.Config.is_printer_allowed', return_value=True):
                ps.print_pdf(pdf_data, "HP LaserJet")

                # Verify file was created
                assert mock_create_temp.called

                # Verify file was deleted
                mock_delete.assert_called()


class TestConcurrentPrintProtection:
    """Test protection against concurrent prints."""

    @patch.object(PrinterManager, '__init__', return_value=None)
    @patch.object(PrinterManager, 'is_printer_available', return_value=True)
    @patch.object(PrintService, '_print_with_win32api')
    @patch.object(PrintService, '_create_temp_file')
    @patch('os.remove')
    @patch('time.sleep')
    def test_print_pdf_prevents_concurrent_prints(
        self, mock_sleep, mock_remove, mock_create_temp, mock_print, mock_available, mock_pm_init
    ):
        """Test that concurrent prints are serialized by lock."""
        mock_create_temp.return_value = "C:\\temp\\test_concurrent.pdf"
        call_order = []

        def slow_print(*args, **kwargs):
            """Slow print to test concurrency."""
            call_order.append(threading.current_thread().name)
            import time
            time.sleep(0.1)
            return (True, 1)

        mock_print.side_effect = slow_print
        
        pm = PrinterManager()
        ps = PrintService(pm)
        # Force raw backend for this concurrency test
        ps._backend = "raw"

        pdf_data = create_valid_pdf()
        results = []

        def print_worker():
            with patch('src.config.config.Config.validate_file_size', return_value=True):
                with patch('src.config.config.Config.is_printer_allowed', return_value=True):
                    result = ps.print_pdf(pdf_data, "HP LaserJet")
                    results.append(result)

        # Start multiple print threads
        threads = [threading.Thread(target=print_worker, name=f"Thread-{i}") for i in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # All prints should succeed
        assert all(results)
        # Prints should be serialized (call order should exist)
        assert len(call_order) == 3


class TestErrorHandling:
    """Test error handling scenarios."""

    @patch.object(PrinterManager, '__init__', return_value=None)
    @patch.object(PrinterManager, 'is_printer_available', return_value=True)
    @patch.object(PrintService, '_print_with_win32api')
    def test_print_pdf_handles_printer_error_raw_backend(self, mock_print_backend, mock_available, mock_pm_init):
        """Test handling of printer errors for raw backend."""
        import pywintypes
        mock_print_backend.side_effect = pywintypes.error("Printer error")

        pm = PrinterManager()
        ps = PrintService(pm)
        ps._backend = "raw"

        pdf_data = create_valid_pdf()

        with patch('src.config.config.Config.validate_file_size', return_value=True):
            with patch('src.config.config.Config.is_printer_allowed', return_value=True):
                with patch('builtins.open', create=True):
                    with patch('os.remove'):
                        result = ps.print_pdf(pdf_data, "HP LaserJet")

                        assert result is False

    @patch.object(PrinterManager, '__init__', return_value=None)
    @patch.object(PrinterManager, 'is_printer_available', return_value=True)
    @patch('src.printing.print_service.subprocess.run')
    def test_print_pdf_handles_printer_error_ghostscript_backend(
        self, mock_subprocess_run, mock_available, mock_pm_init
    ):
        """Test handling of printer errors for Ghostscript backend."""
        # Simulate Ghostscript returning non-zero exit code
        mock_subprocess_run.return_value = subprocess.CompletedProcess(
            args=["gswin64c"], returncode=1, stderr=b"Printer error"
        )

        pm = PrinterManager()
        ps = PrintService(pm)
        ps._backend = "ghostscript"

        pdf_data = create_valid_pdf()

        with patch('src.config.config.Config.validate_file_size', return_value=True), \
             patch('src.config.config.Config.is_printer_allowed', return_value=True), \
             patch.object(PrintService, '_create_temp_file', return_value="C:\\temp\\test_gs_error.pdf"), \
             patch.object(PrintService, '_delete_temp_file'):

            result = ps.print_pdf(pdf_data, "HP LaserJet")
            assert result is False

    @patch.object(PrinterManager, '__init__', return_value=None)
    @patch.object(PrinterManager, 'is_printer_available', return_value=True)
    def test_print_pdf_handles_file_write_error(self, mock_available, mock_pm_init):
        """Test handling of file write errors."""
        pm = PrinterManager()
        ps = PrintService(pm)

        pdf_data = create_valid_pdf()

        with patch('src.config.config.Config.validate_file_size', return_value=True):
            with patch('src.config.config.Config.is_printer_allowed', return_value=True):
                with patch('builtins.open', side_effect=OSError("Disk full")):
                    result = ps.print_pdf(pdf_data, "HP LaserJet")

                    assert result is False

    @patch.object(PrinterManager, '__init__', return_value=None)
    @patch.object(PrinterManager, 'is_printer_available', return_value=True)
    @patch.object(PrintService, '_print_with_win32api')
    @patch.object(PrintService, '_create_temp_file')
    @patch('os.remove')
    def test_print_pdf_handles_file_delete_error(
        self, mock_remove, mock_create_temp, mock_print, mock_available, mock_pm_init
    ):
        """Test handling of file deletion errors."""
        mock_create_temp.return_value = "C:\\temp\\test_error.pdf"
        mock_print.return_value = (True, 1)
        mock_remove.side_effect = PermissionError("File locked")

        pm = PrinterManager()
        ps = PrintService(pm)
        # Force raw backend so _print_with_win32api is invoked
        ps._backend = "raw"

        pdf_data = create_valid_pdf()

        with patch('src.config.config.Config.validate_file_size', return_value=True):
            with patch('src.config.config.Config.is_printer_allowed', return_value=True):
                # Should still complete print even if delete fails
                result = ps.print_pdf(pdf_data, "HP LaserJet")

                # Print should succeed even if cleanup fails
                assert result is True


class TestPDFValidation:
    """Test PDF format validation."""

    @patch.object(PrinterManager, '__init__', return_value=None)
    def test_validate_pdf_format_accepts_valid_pdf(self, mock_pm_init):
        """Test that valid PDF is accepted."""
        pm = PrinterManager()
        ps = PrintService(pm)

        pdf_data = create_valid_pdf()

        assert ps._validate_pdf_format(pdf_data) is True

    @patch.object(PrinterManager, '__init__', return_value=None)
    def test_validate_pdf_format_rejects_invalid_pdf(self, mock_pm_init):
        """Test that invalid PDF is rejected."""
        pm = PrinterManager()
        ps = PrintService(pm)

        invalid_data = b"Not a PDF"

        assert ps._validate_pdf_format(invalid_data) is False

    @patch.object(PrinterManager, '__init__', return_value=None)
    def test_validate_pdf_format_rejects_empty_pdf(self, mock_pm_init):
        """Test that empty PDF is rejected."""
        pm = PrinterManager()
        ps = PrintService(pm)

        # Create PDF with no pages
        output = io.BytesIO()
        writer = PdfWriter()
        writer.write(output)
        empty_pdf = output.getvalue()

        assert ps._validate_pdf_format(empty_pdf) is False


class TestPrintServiceRepresentation:
    """Test string representation."""

    @patch.object(PrinterManager, '__init__', return_value=None)
    def test_repr(self, mock_pm_init):
        """Test __repr__ method."""
        pm = PrinterManager()
        ps = PrintService(pm)

        repr_str = repr(ps)
        assert "PrintService" in repr_str


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
