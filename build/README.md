# Build Instructions - Secure Print Service

This directory contains all tools and scripts needed to build the SecurePrintService.exe executable.

## Prerequisites

1. Python 3.8+ installed
2. All project dependencies installed:
   ```bash
   pip install -r requirements.txt
   ```
3. Build dependencies installed:
   ```bash
   pip install -r build/requirements-build.txt
   ```

## Quick Start

### Option 1: Using Python Script (Recommended)

```bash
python build/build.py
```

### Option 2: Using Batch File (Windows)

```bash
build\build.bat
```

### Option 3: Manual PyInstaller

```bash
pyinstaller build/build.spec --clean
```

## Build Process

The build script performs the following steps:

1. **Check Dependencies**: Verifies PyInstaller is installed
2. **Clean Previous Builds**: Removes old build artifacts
3. **Run PyInstaller**: Creates the executable using build.spec
4. **Verify Executable**: Confirms the .exe was created successfully

## Output

The executable will be created in:
```
dist/SecurePrintService.exe
```

Typical size: 40-60 MB (includes all dependencies)

## Testing the Executable

After building, test the executable:

```bash
python build/test_exe.py
```

Or use the batch file:

```bash
build\test_build.bat
```

The test script will:
- Start the executable
- Test API endpoints (/health, /sync, /disconnect)
- Verify functionality
- Stop the executable

## Cleaning Build Artifacts

To remove all build files:

```bash
build\clean.bat
```

Or manually delete:
- `build/build/` (PyInstaller build cache)
- `build/dist/` (temporary distribution)
- `dist/` (final executable location)

## Build Configuration

### build.spec

The PyInstaller spec file configures:

- **Mode**: One-file (single executable)
- **Console**: Disabled (windowed mode for tray app)
- **Hidden Imports**: All necessary modules (pywin32, pystray, FastAPI, etc.)
- **Excluded Modules**: Tests, tkinter, unnecessary libraries
- **Data Files**: VERSION file included
- **UPX Compression**: Enabled for smaller size

### Customization

Edit `build/build.spec` to:
- Add an icon: Set `icon='path/to/icon.ico'` in the EXE section
- Include additional data files in `datas=[]`
- Add more hidden imports if needed
- Change executable name

#### Adding an Icon

To add a custom icon to the executable:

1. Create or obtain an `.ico` file (Windows icon format)
2. Place it in the project (e.g., `build/icon.ico`)
3. Edit `build/build.spec` and modify the EXE section:
   ```python
   exe = EXE(
       # ... other parameters ...
       icon='build/icon.ico',  # Add this line
   )
   ```
4. Rebuild the executable

**Note**: The icon file must be in `.ico` format. You can convert PNG/JPG to ICO using online tools or image editing software.

**Recommended icon sizes**: 16x16, 32x32, 48x48, 256x256 pixels (multi-resolution ICO file)

## Troubleshooting

### PyInstaller Not Found

```bash
pip install pyinstaller>=6.0.0
```

### Import Errors in Executable

Add missing modules to `hiddenimports` in build.spec:

```python
hiddenimports = [
    'your_missing_module',
    # ... existing imports
]
```

### Executable Too Large

1. Disable UPX compression (may increase size)
2. Remove unnecessary dependencies
3. Use PyInstaller exclusions

### Runtime Errors

1. Check the logs in `%TEMP%\print_service\logs\`
2. Run the executable from command line to see error messages:
   ```bash
   dist\SecurePrintService.exe
   ```
3. Verify all dependencies are included

## Build Requirements

From `requirements-build.txt`:
- pyinstaller>=6.0.0

## Distribution

After successful build, you have two main options:

1. **Portable executable** (simple, no installer):
   - Distribute:
     - `dist/SecurePrintService.exe` (main executable)
     - `scripts/install_windows.ps1` (optional: installation / auto-start helper)
     - `docs/INSTALL_WINDOWS.md` (installation guide)
     - `docs/USER_GUIDE.md` (user documentation)

2. **Standard Windows installer (recommended for IT)**:
   - Requires [Inno Setup](https://jrsoftware.org/isinfo.php) on the build machine.
   - Steps:
     1. Build the executable as usual (`python build/build.py`).
     2. Open `build/installer.iss` in Inno Setup.
     3. Compile the script to produce `dist/SecurePrintServiceSetup.exe`.
   - Distribute only:
     - `dist/SecurePrintServiceSetup.exe` (classic installer for admins)

## Notes

- Build time: 2-5 minutes depending on system
- The executable is portable (no installation required to run)
- All dependencies are embedded (no Python installation needed on target)
- Windows Defender may flag the exe during first build (false positive)

## Version Information

The VERSION file in the project root is embedded in the executable and can be read at runtime.

Current version: 1.0.0

---

For more information, see the main project README.md
