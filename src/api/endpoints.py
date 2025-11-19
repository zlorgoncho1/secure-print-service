"""
API Endpoints for Secure Print Service.

Provides three main endpoints:
- POST /sync: Generate new token and return printer info
- POST /print: Print PDF with token validation
- POST /disconnect: Invalidate active token
"""

import io
from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from pydantic import BaseModel, Field
from PyPDF2 import PdfReader
from PyPDF2.errors import PdfReadError

from src.config import config
from src.logging import logger
from src.token import TokenManager, token_manager
from src.printing import PrinterManager, PrintService
from src.api.server import get_printer_manager, get_print_service


# Pydantic models for request/response validation
class SyncResponse(BaseModel):
    """Response model for /sync endpoint."""
    token: str = Field(..., description="Generated authentication token")
    status: str = Field(..., description="Connection status")
    printer: Optional[str] = Field(None, description="Default printer name if configured")


class PrintResponse(BaseModel):
    """Response model for /print endpoint."""
    success: bool = Field(..., description="Whether print was successful")
    message: str = Field(..., description="Result message")


class DisconnectRequest(BaseModel):
    """Request model for /disconnect endpoint."""
    token: str = Field(
        ...,
        description="Token to invalidate",
        min_length=64,
        max_length=64,
        pattern=r"^[0-9a-fA-F]{64}$",
    )


class DisconnectResponse(BaseModel):
    """Response model for /disconnect endpoint."""
    success: bool = Field(..., description="Whether disconnect was successful")
    message: str = Field(..., description="Result message")


# Create router
router = APIRouter()


# Utility functions
def validate_pdf_content_type(content_type: Optional[str]) -> bool:
    """
    Validate that uploaded file has PDF content type.

    Args:
        content_type: Content-Type header value

    Returns:
        bool: True if valid PDF content type
    """
    if not content_type:
        return False

    valid_types = ["application/pdf", "application/x-pdf"]
    return content_type.lower() in valid_types


def validate_pdf_filename(filename: Optional[str]) -> bool:
    """
    Validate that filename has .pdf extension.

    Args:
        filename: Name of uploaded file

    Returns:
        bool: True if filename ends with .pdf
    """
    if not filename:
        return False

    return filename.lower().endswith('.pdf')


def validate_pdf_structure(pdf_data: bytes) -> bool:
    """
    Validate that data is a valid PDF file.

    Args:
        pdf_data: PDF content to validate

    Returns:
        bool: True if valid PDF structure
    """
    try:
        pdf_stream = io.BytesIO(pdf_data)
        reader = PdfReader(pdf_stream)

        # Must have at least one page
        if len(reader.pages) == 0:
            return False

        return True

    except (PdfReadError, Exception):
        return False


async def read_uploaded_file(file: UploadFile, max_size: int) -> bytes:
    """
    Read uploaded file content with size validation.

    Args:
        file: Uploaded file from FastAPI
        max_size: Maximum allowed file size in bytes

    Returns:
        bytes: File content

    Raises:
        HTTPException: If file is too large or cannot be read
    """
    try:
        # Read file content
        content = await file.read()

        # Validate size
        if len(content) > max_size:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Maximum size is {max_size / (1024*1024):.0f} MB"
            )

        return content

    except HTTPException:
        # Re-raise HTTPException as-is (e.g., 413 for oversized files)
        raise
    except Exception as e:
        logger.error(f"Error reading uploaded file: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to read uploaded file"
        )


# Endpoints

@router.post("/sync", response_model=SyncResponse)
async def sync_endpoint(
    printer_manager: PrinterManager = Depends(get_printer_manager)
):
    """
    Generate new authentication token and return printer information.

    This endpoint:
    1. Generates a new cryptographically secure token
    2. Automatically invalidates any previous token
    3. Returns the token along with current printer configuration

    Args:
        printer_manager: Injected PrinterManager instance

    Returns:
        SyncResponse: Token, status, and printer information

    Raises:
        HTTPException: 500 if token generation fails
    """
    try:
        # Generate new token (automatically invalidates old token)
        new_token = token_manager.generate_token()

        # Get default printer
        default_printer = printer_manager.get_default_printer()

        # Return response
        return SyncResponse(
            token=new_token,
            status="connected",
            printer=default_printer
        )

    except Exception as e:
        logger.error(f"Token generation failed: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to generate authentication token"
        )


@router.post("/print", response_model=PrintResponse)
async def print_endpoint(
    token: str = Form(..., description="Authentication token from /sync"),
    pdf: UploadFile = File(..., description="PDF file to print"),
    printer_manager: PrinterManager = Depends(get_printer_manager),
    print_service: PrintService = Depends(get_print_service)
):
    """
    Print a PDF file to the configured printer.

    This endpoint:
    1. Validates the authentication token
    2. Validates the PDF file (format, size, structure)
    3. Checks printer availability
    4. Prints the PDF silently
    5. Cleans up temporary files

    Args:
        token: Valid authentication token from /sync
        pdf: PDF file to print
        printer_manager: Injected PrinterManager instance
        print_service: Injected PrintService instance

    Returns:
        PrintResponse: Success status and message

    Raises:
        HTTPException:
            - 401 if token is invalid or missing
            - 400 if PDF is invalid or no printer configured
            - 413 if PDF is too large
            - 500 if printing fails
    """
    # Validate token presence
    if not token:
        logger.log_security_event("INVALID_TOKEN", "Print attempt without token")
        raise HTTPException(status_code=401, detail="Authentication token required")

    # Validate token format (64 hexadecimal characters)
    if len(token) != 64 or any(c not in "0123456789abcdefABCDEF" for c in token):
        logger.log_security_event("INVALID_TOKEN", "Print attempt with malformed token format")
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    if not token_manager.validate_token(token):
        logger.log_security_event("INVALID_TOKEN", "Print attempt with invalid token")
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    # Validate PDF content type
    if not validate_pdf_content_type(pdf.content_type):
        logger.log_security_event(
            "INVALID_FILE_TYPE",
            f"Print rejected: invalid content type {pdf.content_type}"
        )
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Expected PDF, got {pdf.content_type}"
        )

    # Validate PDF filename
    if not validate_pdf_filename(pdf.filename):
        logger.log_security_event(
            "INVALID_FILE_TYPE",
            f"Print rejected: invalid filename {pdf.filename}"
        )
        raise HTTPException(
            status_code=400,
            detail="Invalid filename. Must be a .pdf file"
        )

    # Read and validate file size
    pdf_data = await read_uploaded_file(pdf, config.MAX_PDF_SIZE)

    # Validate PDF structure
    if not validate_pdf_structure(pdf_data):
        logger.log_security_event("INVALID_PDF", "Print rejected: invalid PDF structure")
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file structure"
        )

    # Get default printer
    printer_name = printer_manager.get_default_printer()

    if not printer_name:
        logger.warning("Print attempt without configured printer")
        raise HTTPException(
            status_code=400,
            detail="No printer configured. Please configure a printer first"
        )

    # Log print request details
    logger.info(f"Print request validated for printer: {printer_name}")
    logger.info(f"PDF validated: {len(pdf_data)} bytes, filename: {pdf.filename}")
    logger.info(f"Initiating print job: {printer_name}, size: {len(pdf_data)} bytes")

    # Print PDF
    success = print_service.print_pdf(pdf_data, printer_name)

    if success:
        return PrintResponse(
            success=True,
            message=f"PDF printed successfully to {printer_name}"
        )
    else:
        raise HTTPException(
            status_code=500,
            detail="Print job failed. Check printer status"
        )


@router.post("/disconnect", response_model=DisconnectResponse)
async def disconnect_endpoint(request: DisconnectRequest):
    """
    Invalidate the current authentication token.

    This endpoint:
    1. Validates the token
    2. Invalidates it to prevent further use
    3. Logs the disconnection event

    After disconnection:
    - All print requests will fail with 401
    - A new /sync is required to generate a new token

    Args:
        request: DisconnectRequest containing token to invalidate

    Returns:
        DisconnectResponse: Success status and message

    Raises:
        HTTPException:
            - 401 if token is invalid or missing
            - 500 if invalidation fails
    """
    # Validate token
    if not request.token:
        logger.log_security_event("INVALID_TOKEN", "Disconnect attempt without token")
        raise HTTPException(status_code=401, detail="Authentication token required")

    if not token_manager.validate_token(request.token):
        logger.log_security_event("INVALID_TOKEN", "Disconnect attempt with invalid token")
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    # Invalidate token
    try:
        token_manager.invalidate_token()

        return DisconnectResponse(
            success=True,
            message="Disconnected successfully"
        )

    except Exception as e:
        logger.error(f"Token invalidation failed: {e}")
        raise HTTPException(
            status_code=500,
            detail="Failed to invalidate token"
        )


# Health check endpoint (optional, for monitoring)
@router.get("/health")
async def health_check():
    """
    Simple health check endpoint.

    Returns:
        dict: Service health status
    """
    return {
        "status": "healthy",
        "service": "Secure Print Service",
        "version": config.get_version()
    }
