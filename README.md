# Secure Print Service

A secure micro-service for local PDF printing with token-based authentication and strict security controls.

## Overview

This application provides a secure HTTP API for printing PDF files to local printers **on Windows**.  
It runs as a local server (127.0.0.1 only), exposes a small set of endpoints, and implements multiple
security measures to prevent unauthorized access and misuse. A system tray icon allows the user to
select the physical printer and monitor the connection state.

## Architecture

### Modular Structure

```
src/
├── api/          # HTTP API endpoints (FastAPI)
├── token/        # Token generation and validation
├── printing/     # Print job management
├── config/       # Application configuration
├── logging/      # Logging and audit trails
└── ui/           # System tray interface
```

### Technology Stack

- **FastAPI**: Modern web framework with automatic validation
- **Uvicorn**: High-performance ASGI server
- **PyPDF2**: PDF validation and verification
- **pywin32**: Windows printer management
- **pystray**: System tray integration

## Security Features

1. **Local-only Access**: Server binds to 127.0.0.1 only
2. **Token Authentication**: Single-use tokens for API access
3. **Printer Restrictions**: Blocks virtual PDF printers
4. **File Size Limits**: Maximum 50 MB per PDF
5. **Temporary Storage**: Automatic cleanup of processed files
6. **Audit Logging**: All operations logged with sensitive data masking

## Installation

### For administrators / end users (recommended)

The recommended way to install the service on user machines is via the **Windows installer**:

1. Obtain `SecurePrintServiceSetup.exe` (built with Inno Setup).
2. Run it as administrator.
3. Leave the option _“Démarrer Secure Print Service automatiquement (tâche planifiée, privilèges élevés)”_ checked.

This:
- Installs the application under `C:\Program Files\Secure Print Service` by default.
- Registers a Windows **scheduled task** so the service starts automatically at boot with elevated privileges.

Details: see `docs/INSTALL_WINDOWS.md`.

### For developers (from source)

1. Clone or download this repository.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the application directly:

```bash
python src/main.py
```

4. For packaging as a single `.exe` (PyInstaller):

```bash
python build/build.py
```

See `build/README.md` and `docs/DEVELOPER.md` for more details.

## Configuration

All configuration is hardcoded for security (see `src/config/config.py`):

- **Server Host**: 127.0.0.1 (localhost only)
- **Server Port**: 8765
- **Temporary Directory**: System temp folder + `print_service`
- **Forbidden Printers**: Virtual PDF printers blocked
- **Max PDF Size**: 50 MB

## Documentation

- `docs/API.md` – HTTP API contract (`/sync`, `/print`, `/disconnect`, `/health`).
- `docs/INSTALL_WINDOWS.md` – Windows installation & auto-start (installer + scripts).
- `docs/USER_GUIDE.md` – End-user documentation (tray icon, workflow, troubleshooting).
- `docs/DEVELOPER.md` – Architecture, modules, tests, and build pipeline.
- `docs/FRONTEND_IMPLEMENTATION.md` – Angular frontend that consumes this API.

Roadmap and phase status are tracked in `state/todo.md`.

## License

Proprietary - Internal use only

## Security Notice

This application is designed for secure local printing only. Never expose the API to external networks or modify the localhost binding.
