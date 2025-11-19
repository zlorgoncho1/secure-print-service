# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller build specification for Secure Print Service.

This spec file configures PyInstaller to create a single-file executable
with all necessary dependencies embedded.
"""

import os
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# Get the base directory (project root)
block_cipher = None
base_dir = os.path.abspath(os.path.join(SPECPATH, '..'))

# Collect all hidden imports
hiddenimports = [
    # Windows-specific
    'win32timezone',
    'win32api',
    'win32con',
    'win32print',
    'win32com.client',
    'pywintypes',
    
    # FastAPI and dependencies
    'uvicorn',
    'uvicorn.logging',
    'uvicorn.loops',
    'uvicorn.loops.auto',
    'uvicorn.protocols',
    'uvicorn.protocols.http',
    'uvicorn.protocols.http.auto',
    'uvicorn.protocols.websockets',
    'uvicorn.protocols.websockets.auto',
    'uvicorn.lifespan',
    'uvicorn.lifespan.on',
    
    # FastAPI
    'fastapi',
    'fastapi.responses',
    'starlette',
    'starlette.responses',
    'starlette.routing',
    'starlette.middleware',
    'starlette.middleware.cors',
    
    # Pydantic
    'pydantic',
    'pydantic.fields',
    'pydantic.main',
    
    # PIL/Pillow for tray icon
    'PIL',
    'PIL.Image',
    'PIL.ImageDraw',
    
    # Pystray
    'pystray',
    'pystray._win32',
    
    # PDF handling
    'PyPDF2',
    
    # Our modules
    'src',
    'src.api',
    'src.api.server',
    'src.api.endpoints',
    'src.token',
    'src.token.token_manager',
    'src.printing',
    'src.printing.printer_manager',
    'src.printing.print_service',
    'src.config',
    'src.config.config',
    'src.logging',
    'src.logging.logger',
    'src.ui',
    'src.ui.tray_icon',
]

# Analysis configuration
a = Analysis(
    [os.path.join(base_dir, 'src', 'main.py')],
    pathex=[base_dir],
    binaries=[],
    datas=[
        # Application metadata
        (os.path.join(base_dir, 'VERSION'), '.'),
        # Embedded binaries (e.g., Ghostscript) and related resources
        (os.path.join(base_dir, 'bin'), 'bin'),
    ],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tests',
        'pytest',
        'unittest',
        'tkinter',
        '_tkinter',
        'matplotlib',
        'numpy',
        'pandas',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# PYZ (Python archive)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# EXE configuration
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='SecurePrintService',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # No console window (windowed mode for tray app)
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # Add icon path here if available: icon='path/to/icon.ico'
)
