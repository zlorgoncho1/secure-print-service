"""
Print Service Module for Secure Print Service.

Handles PDF printing with silent operation, temporary file management,
and concurrent print protection.
"""

import io
import os
import tempfile
import threading
import time
from typing import Optional, Tuple
import subprocess
import win32api
import win32print
import win32con
from win32com.shell import shell, shellcon
import pywintypes
from PyPDF2 import PdfReader
from PyPDF2.errors import PdfReadError

from .printer_manager import PrinterManager


class PrintService:
    """
    Secure PDF printing service with guaranteed silent operation.

    Features:
    - Accepts PDF data as bytes
    - Validates PDF format and size
    - Creates secure temporary files atomically (using mkstemp)
    - Guaranteed silent Windows printing (no visible windows or popups)
    - Automatic temporary file cleanup with exponential backoff retry
    - Print job verification via win32print APIs
    - Concurrent print protection with locking
    - Comprehensive error handling with specific exception types
    - Orphaned file cleanup on startup

    Security:
    - Validates printer is not forbidden (hardcoded list + pattern matching)
    - Validates printer name contains only safe characters (prevents injection)
    - Validates PDF size within limits
    - Validates PDF format before printing
    - Temporary file deletion with retry logic
    - All operations logged with security events

    Printing Method:
    - Backend "raw": Direct spooler API (win32print.StartDocPrinter/WritePrinter)
      - Sends PDF bytes directly to Windows print spooler
      - No external processes or viewers launched
      - Requires printer/driver support for raw PDF
    - Backend "ghostscript": Headless Ghostscript rendering (CREATE_NO_WINDOW flag)
      - Renders PDF via embedded Ghostscript binary
      - Prints through Windows printer driver (mswinpr2 device)
      - Maximum compatibility while remaining silent
    - Verifies print job was queued using win32print.EnumJobs()
    - Returns job ID for traceability
    - Backend selection via config.PRINT_BACKEND (default: "ghostscript")
    """

    def __init__(self, printer_manager: PrinterManager):
        """
        Initialize the PrintService.

        Args:
            printer_manager: PrinterManager instance for printer validation
        """
        # Import here to avoid circular imports
        from src.config import config
        from src.logging import logger

        self._printer_manager = printer_manager
        self._config = config
        self._logger = logger
        self._print_lock = threading.Lock()
        # Select print backend (raw spooler or Ghostscript)
        self._backend = getattr(self._config, "PRINT_BACKEND", "raw")

        # Ensure temporary directory exists
        self._config.ensure_temp_dir()

        # Clean up orphaned temporary files on startup
        self._cleanup_orphaned_temp_files()

        self._logger.info("PrintService initialized")

    def print_pdf(self, pdf_data: bytes, printer_name: str) -> bool:
        """
        Print PDF data to specified printer with silent operation.

        Complete workflow:
        1. Validate inputs (data, printer, size, format)
        2. Create temporary file
        3. Print silently using Windows API
        4. Delete temporary file
        5. Log results

        Args:
            pdf_data: PDF file content as bytes
            printer_name: Target printer name

        Returns:
            bool: True if print successful, False otherwise

        Thread-safe: Yes (uses internal lock)
        Side effects: Creates and deletes temporary file
        """
        temp_file_path: Optional[str] = None

        try:
            # Acquire lock to prevent concurrent prints
            with self._print_lock:
                # Step 1: Validate inputs
                if not self._validate_inputs(pdf_data, printer_name):
                    return False

                # Step 2: Validate PDF format
                if not self._validate_pdf_format(pdf_data):
                    self._logger.log_print_attempt(
                        printer_name,
                        False,
                        error="Invalid PDF format"
                    )
                    return False

                # Step 3: Create temporary file
                temp_file_path = self._create_temp_file(pdf_data)
                if not temp_file_path:
                    self._logger.log_print_attempt(
                        printer_name,
                        False,
                        error="Failed to create temporary file"
                    )
                    return False

                # Step 4: Print using selected backend
                file_name = os.path.basename(temp_file_path)

                if self._backend == "ghostscript":
                    success, job_id = self._print_with_ghostscript(temp_file_path, printer_name)
                else:
                    success, job_id = self._print_with_win32api(temp_file_path, printer_name)

                # Step 5: Log result
                if success:
                    log_msg = f"Print job queued"
                    if job_id:
                        log_msg += f" (Job ID: {job_id})"
                    self._logger.log_print_attempt(
                        printer_name,
                        True,
                        file_name=file_name
                    )
                    self._logger.info(log_msg)
                else:
                    self._logger.log_print_attempt(
                        printer_name,
                        False,
                        file_name=file_name,
                        error="Print command failed"
                    )

                return success

        except pywintypes.error as e:
            self._logger.error(f"Windows API error during print: {e}")
            self._logger.log_print_attempt(
                printer_name,
                False,
                error=f"Windows error: {e}"
            )
            return False

        except OSError as e:
            self._logger.error(f"File system error during print: {e}")
            self._logger.log_print_attempt(
                printer_name,
                False,
                error=f"File system error: {e}"
            )
            return False

        except PermissionError as e:
            self._logger.error(f"Permission error during print: {e}")
            self._logger.log_print_attempt(
                printer_name,
                False,
                error=f"Permission denied: {e}"
            )
            return False

        except Exception as e:
            # Log unexpected exceptions but don't expose internal details
            self._logger.error(f"Unexpected error during print: {type(e).__name__}: {e}")
            self._logger.log_print_attempt(
                printer_name,
                False,
                error="Unexpected error occurred"
            )
            # Re-raise truly unexpected exceptions for debugging
            raise

        finally:
            # Always try to delete temporary file
            if temp_file_path:
                self._delete_temp_file(temp_file_path)

    def _validate_inputs(self, pdf_data: bytes, printer_name: str) -> bool:
        """
        Validate print inputs.

        Args:
            pdf_data: PDF content to validate
            printer_name: Printer name to validate

        Returns:
            bool: True if all inputs valid, False otherwise
        """
        # Validate PDF data
        if not pdf_data or len(pdf_data) == 0:
            self._logger.warning("Print rejected: empty PDF data")
            return False

        # Validate file size
        if not self._config.validate_file_size(len(pdf_data)):
            self._logger.log_security_event(
                "OVERSIZED_PDF",
                f"Print rejected: PDF size {len(pdf_data)} bytes exceeds limit"
            )
            return False

        # Validate printer name
        if not printer_name or not isinstance(printer_name, str):
            self._logger.warning("Print rejected: invalid printer name")
            return False

        # Check if printer is forbidden
        if not self._config.is_printer_allowed(printer_name):
            self._logger.log_security_event(
                "FORBIDDEN_PRINTER",
                f"Print rejected: attempted to use forbidden printer: {printer_name}"
            )
            return False

        # Check if printer is available
        if not self._printer_manager.is_printer_available(printer_name):
            self._logger.warning(f"Print rejected: printer '{printer_name}' is not available")
            return False

        return True

    def _validate_pdf_format(self, pdf_data: bytes) -> bool:
        """
        Validate that data is a valid PDF file.

        Uses PyPDF2 to verify PDF structure.

        Args:
            pdf_data: Data to validate

        Returns:
            bool: True if valid PDF, False otherwise
        """
        try:
            # Try to parse as PDF
            pdf_stream = io.BytesIO(pdf_data)
            reader = PdfReader(pdf_stream)

            # Check that PDF has at least one page
            if len(reader.pages) == 0:
                self._logger.warning("PDF validation failed: no pages")
                return False

            return True

        except PdfReadError as e:
            self._logger.warning(f"PDF validation failed: {e}")
            return False

        except Exception as e:
            self._logger.error(f"PDF validation error: {e}")
            return False

    def _create_temp_file(self, pdf_data: bytes) -> Optional[str]:
        """
        Create temporary PDF file atomically with unique name.

        Uses tempfile.mkstemp() to create the file atomically, preventing
        race conditions that could occur with tempfile.mktemp().

        Args:
            pdf_data: PDF content to write

        Returns:
            str | None: Path to temporary file, or None if failed
        """
        fd = None
        try:
            # Create temporary file atomically (creates file and returns fd)
            fd, temp_file_path = tempfile.mkstemp(
                suffix='.pdf',
                dir=self._config.TEMP_DIR
            )

            # Write PDF data using the file descriptor
            os.write(fd, pdf_data)

            # Close the file descriptor
            os.close(fd)
            fd = None

            self._logger.debug(f"Created temporary file: {os.path.basename(temp_file_path)}")
            return temp_file_path

        except OSError as e:
            self._logger.error(f"Failed to create temporary file: {e}")
            if fd is not None:
                try:
                    os.close(fd)
                except Exception:
                    pass
            return None

        except Exception as e:
            self._logger.error(f"Unexpected error creating temporary file: {e}")
            if fd is not None:
                try:
                    os.close(fd)
                except Exception:
                    pass
            return None

    def _print_with_win32api(self, temp_file_path: str, printer_name: str) -> Tuple[bool, Optional[int]]:
        """
        Print PDF data using the Windows print spooler directly (no viewer).

        This implementation sends the raw PDF bytes to the printer using
        win32print.StartDocPrinter/WritePrinter. No PDF viewer or external
        application is launched, guaranteeing that the PDF is never opened
        in a visible window.

        Args:
            temp_file_path: Path to the temporary PDF file
            printer_name: Target printer name (must be validated and safe)

        Returns:
            Tuple[bool, Optional[int]]: (success, job_id)
                - success: True if the spooler accepted the job
                - job_id: Print job ID if available, None otherwise
        """
        printer_handle = None
        job_id: Optional[int] = None

        try:
            # Open printer handle
            printer_handle = win32print.OpenPrinter(printer_name)
            if not printer_handle:
                self._logger.error(f"Failed to open printer: {printer_name}")
                return False, None

            # Read PDF bytes from temporary file
            with open(temp_file_path, "rb") as f:
                pdf_bytes = f.read()

            if not pdf_bytes:
                self._logger.error("Temporary PDF file is empty")
                return False, None

            # Configure document info: (doc name, output file, data type)
            # Use RAW so data is passed unchanged to the driver.
            doc_info = ("SecurePrintService", None, "RAW")

            # Start document and page; StartDocPrinter returns job ID
            job_id = win32print.StartDocPrinter(printer_handle, 1, doc_info)
            win32print.StartPagePrinter(printer_handle)
            win32print.WritePrinter(printer_handle, pdf_bytes)
            win32print.EndPagePrinter(printer_handle)
            win32print.EndDocPrinter(printer_handle)

            # Give the spooler a moment to register the job
            delay = self._config.PRINT_JOB_VERIFICATION_DELAY_SECONDS
            time.sleep(delay)

            # Optionally verify that the job appears in the queue
            if job_id and self._verify_print_job_queued(printer_name, job_id):
                self._logger.debug(f"Print job {job_id} verified in queue")
            elif job_id:
                self._logger.warning(f"Print job {job_id} not found in queue after verification delay")

            return True, job_id

        except pywintypes.error as e:
            self._logger.error(f"Windows print error: {e}")
            return False, None

        except Exception as e:
            self._logger.error(f"Unexpected print error: {e}")
            return False, None

        finally:
            if printer_handle:
                try:
                    win32print.ClosePrinter(printer_handle)
                except Exception:
                    pass

    def _print_with_ghostscript(self, temp_file_path: str, printer_name: str) -> Tuple[bool, Optional[int]]:
        """
        Print PDF using an embedded Ghostscript binary in headless mode.

        Ghostscript renders the PDF and sends it to the Windows printer
        driver (mswinpr2 device). No PDF viewer or UI is ever launched.

        Args:
            temp_file_path: Path to PDF file
            printer_name: Target printer name

        Returns:
            Tuple[bool, Optional[int]]: (success, job_id or None)
        """
        gs_path = getattr(self._config, "GHOSTSCRIPT_PATH", "gswin64c.exe")
        timeout = getattr(self._config, "GHOSTSCRIPT_TIMEOUT_SECONDS", 60.0)

        try:
            # Build Ghostscript command line.
            # -dBATCH -dNOPAUSE : no interaction, exit after processing
            # -sDEVICE=mswinpr2 : render via Windows printer driver
            # -sOutputFile="%printer%<name>" : target specific printer
            cmd = [
                gs_path,
                "-dBATCH",
                "-dNOPAUSE",
                "-sDEVICE=mswinpr2",
                f"-sOutputFile=%printer%{printer_name}",
                temp_file_path,
            ]

            self._logger.debug(f"Invoking Ghostscript: {' '.join(cmd)}")

            # Run Ghostscript in a hidden console window (no UI)
            # Note: CREATE_NO_WINDOW is Windows-only; guard for portability.
            creationflags = 0
            if os.name == "nt":
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

            completed = subprocess.run(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=timeout,
                creationflags=creationflags,
                check=False,
            )

            if completed.returncode != 0:
                self._logger.error(
                    f"Ghostscript print failed (code={completed.returncode}): "
                    f"{completed.stderr.decode(errors='ignore')}"
                )
                return False, None

            # Ghostscript itself spools to the printer; we don't have a direct
            # job ID here. Subsequent verification can still look at the queue
            # if needed, but we return None for job_id.
            return True, None

        except subprocess.TimeoutExpired:
            self._logger.error("Ghostscript print timed out")
            return False, None

        except FileNotFoundError:
            self._logger.error(
                f"Ghostscript executable not found at '{gs_path}'. "
                "Ensure it is embedded with the application or available in PATH."
            )
            return False, None

        except Exception as e:
            self._logger.error(f"Unexpected Ghostscript error: {e}")
            return False, None

    def _get_latest_job_id(self, printer_name: str) -> Optional[int]:
        """
        Get the ID of the most recent print job for a printer.

        Args:
            printer_name: Name of the printer

        Returns:
            int | None: Job ID if found, None otherwise
        """
        try:
            printer_handle = win32print.OpenPrinter(printer_name)
            if not printer_handle:
                return None

            # Get jobs - level 2 provides more information
            jobs = win32print.EnumJobs(printer_handle, 0, -1, 2)
            win32print.ClosePrinter(printer_handle)

            if jobs:
                # Return the most recent job (last in list)
                latest_job = jobs[-1]
                return latest_job['JobId']

            return None

        except Exception as e:
            self._logger.debug(f"Could not retrieve job ID: {e}")
            return None

    def _describe_job_status(self, status: int) -> str:
        """
        Return a human-readable description of a Windows print job status bitmask.

        Args:
            status: Status bitmask from JOB_INFO structure

        Returns:
            str: Comma-separated list of active status flags or an OK/unknown description.
        """
        if status == 0:
            return "OK (no status flags)"

        flags = {
            0x00000001: "PAUSED",
            0x00000002: "ERROR",
            0x00000004: "DELETING",
            0x00000008: "SPOOLING",
            0x00000010: "PRINTING",
            0x00000020: "OFFLINE",
            0x00000040: "PAPER_OUT",
            0x00000080: "PRINTED",
            0x00000100: "DELETED",
            0x00000200: "BLOCKED_DEVQ",
            0x00000400: "USER_INTERVENTION",
            0x00000800: "RESTART",
            0x00001000: "COMPLETE",
            0x00002000: "RETAINED",
            0x00004000: "RENDERING_LOCALLY",
        }

        active = [name for bit, name in flags.items() if status & bit]
        if not active:
            return f"UNKNOWN_STATUS(0x{status:04X})"

        return ", ".join(active)

    def _verify_print_job_queued(self, printer_name: str, job_id: Optional[int]) -> bool:
        """
        Verify that a print job was successfully queued.

        Args:
            printer_name: Name of the printer
            job_id: Job ID to verify (if None, checks for any recent job)

        Returns:
            bool: True if job is found in queue, False otherwise
        """
        try:
            printer_handle = win32print.OpenPrinter(printer_name)
            if not printer_handle:
                return False

            # Get jobs - level 2 provides status information
            jobs = win32print.EnumJobs(printer_handle, 0, -1, 2)
            win32print.ClosePrinter(printer_handle)

            if not jobs:
                return False

            if job_id is not None:
                # Look for specific job ID
                for job in jobs:
                    if job.get('JobId') == job_id:
                        status = job.get('Status', 0)
                        # Accept typical "good" statuses: queued, spooling, printing,
                        # rendered locally, or already completed/printed.
                        if status == 0 or status & (0x00000008 | 0x00000010 | 0x00000080 | 0x00001000 | 0x00004000):
                            return True

                        # Log non-queued or error states for diagnostics
                        description = self._describe_job_status(status)
                        self._logger.warning(
                            f"Print job {job_id} on printer '{printer_name}' has non-queued status: {description}"
                        )
                        return False
            else:
                # No specific job ID, check if most recent job is valid
                latest_job = jobs[-1]
                status = latest_job.get('Status', 0)
                if status == 0 or status & (0x00000008 | 0x00000010 | 0x00000080 | 0x00001000 | 0x00004000):
                    return True

                description = self._describe_job_status(status)
                self._logger.warning(
                    f"Latest print job on printer '{printer_name}' has non-queued status: {description}"
                )
                return False

            return False

        except Exception as e:
            self._logger.debug(f"Could not verify print job: {e}")
            return False

    def _delete_temp_file(self, temp_file_path: str, max_retries: int = 5) -> None:
        """
        Delete temporary file with retry logic and exponential backoff.

        Files may be locked by Windows print spooler, so retry
        with exponential backoff delay if deletion fails.

        Args:
            temp_file_path: Path to file to delete
            max_retries: Maximum number of deletion attempts (default: 5)
        """
        if not temp_file_path or not os.path.exists(temp_file_path):
            return

        # Exponential backoff delays: 0.5s, 1s, 2s, 4s, 8s
        delays = [0.5, 1.0, 2.0, 4.0, 8.0]

        for attempt in range(max_retries):
            try:
                # Try to delete the file
                os.remove(temp_file_path)
                self._logger.debug(f"Deleted temporary file: {os.path.basename(temp_file_path)}")
                return

            except PermissionError:
                # File might be locked by print spooler
                if attempt < max_retries - 1:
                    delay = delays[min(attempt, len(delays) - 1)]
                    time.sleep(delay)
                    continue
                else:
                    self._logger.warning(
                        f"Failed to delete temporary file after {max_retries} attempts: {os.path.basename(temp_file_path)}"
                    )

            except FileNotFoundError:
                # File already deleted, nothing to do
                self._logger.debug(f"Temporary file already deleted: {os.path.basename(temp_file_path)}")
                return

            except Exception as e:
                self._logger.error(f"Error deleting temporary file: {e}")
                return

    def _cleanup_orphaned_temp_files(self) -> None:
        """
        Clean up orphaned temporary PDF files on service startup.

        Removes PDF files in the temporary directory that are older than
        the configured maximum age. This prevents accumulation of temporary
        files if the service crashes or is terminated unexpectedly.

        Side effects:
            Deletes old PDF files from TEMP_DIR
        """
        try:
            if not os.path.exists(self._config.TEMP_DIR):
                return

            max_age_seconds = self._config.TEMP_FILE_MAX_AGE_MINUTES * 60
            current_time = time.time()
            deleted_count = 0

            # Iterate through files in temp directory
            for filename in os.listdir(self._config.TEMP_DIR):
                if not filename.endswith('.pdf'):
                    continue

                file_path = os.path.join(self._config.TEMP_DIR, filename)

                try:
                    # Check file age
                    file_mtime = os.path.getmtime(file_path)
                    file_age = current_time - file_mtime

                    if file_age > max_age_seconds:
                        # File is too old, delete it
                        os.remove(file_path)
                        deleted_count += 1
                        self._logger.debug(f"Cleaned up orphaned temp file: {filename}")

                except OSError as e:
                    # File might be locked or already deleted
                    self._logger.debug(f"Could not check/delete temp file {filename}: {e}")
                    continue

            if deleted_count > 0:
                self._logger.info(f"Cleaned up {deleted_count} orphaned temporary file(s)")

        except Exception as e:
            # Don't fail startup if cleanup fails
            self._logger.warning(f"Failed to cleanup orphaned temp files: {e}")

    def __repr__(self) -> str:
        """String representation of PrintService."""
        return f"PrintService(printer_manager={self._printer_manager})"
