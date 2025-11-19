"""
Build script for Secure Print Service.

This script automates the PyInstaller build process:
- Checks dependencies
- Cleans previous builds
- Runs PyInstaller
- Verifies executable creation
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path

# Try to import colorama for Windows compatibility
try:
    import colorama
    colorama.init()  # Initialize colorama for Windows
    USE_COLORS = True
except ImportError:
    USE_COLORS = False

# Colors for terminal output
class Colors:
    if USE_COLORS:
        GREEN = '\033[92m'
        YELLOW = '\033[93m'
        RED = '\033[91m'
        CYAN = '\033[96m'
        END = '\033[0m'
    else:
        GREEN = ''
        YELLOW = ''
        RED = ''
        CYAN = ''
        END = ''

def print_success(msg):
    print(f"{Colors.GREEN}✓ {msg}{Colors.END}")

def print_info(msg):
    print(f"{Colors.CYAN}ℹ {msg}{Colors.END}")

def print_warning(msg):
    print(f"{Colors.YELLOW}⚠ {msg}{Colors.END}")

def print_error(msg):
    print(f"{Colors.RED}✗ {msg}{Colors.END}")

def print_header(msg):
    print(f"\n{Colors.CYAN}{'=' * 60}{Colors.END}")
    print(f"{Colors.CYAN}{msg.center(60)}{Colors.END}")
    print(f"{Colors.CYAN}{'=' * 60}{Colors.END}\n")

# Get paths
SCRIPT_DIR = Path(__file__).parent.absolute()
PROJECT_ROOT = SCRIPT_DIR.parent
BUILD_DIR = PROJECT_ROOT / 'build'
DIST_DIR = PROJECT_ROOT / 'dist'
SPEC_FILE = BUILD_DIR / 'build.spec'

def check_dependencies():
    """Check if PyInstaller is installed."""
    print_info("Checking dependencies...")
    
    try:
        import PyInstaller
        print_success(f"PyInstaller found: version {PyInstaller.__version__}")
        return True
    except ImportError:
        print_error("PyInstaller not found!")
        print_info("Install it with: pip install pyinstaller")
        return False

def clean_build():
    """Clean previous build artifacts."""
    print_info("Cleaning previous builds...")
    
    dirs_to_clean = [
        BUILD_DIR / 'build',
        BUILD_DIR / 'dist',
        DIST_DIR,
    ]
    
    for dir_path in dirs_to_clean:
        if dir_path.exists():
            print_info(f"  Removing {dir_path}")
            shutil.rmtree(dir_path)
    
    # Clean __pycache__
    for pycache in PROJECT_ROOT.rglob('__pycache__'):
        shutil.rmtree(pycache)
    
    print_success("Build directories cleaned")

def run_pyinstaller():
    """Run PyInstaller with the spec file."""
    print_info("Running PyInstaller...")
    
    if not SPEC_FILE.exists():
        print_error(f"Spec file not found: {SPEC_FILE}")
        return False
    
    # Change to project root for build
    original_dir = os.getcwd()
    os.chdir(PROJECT_ROOT)
    
    try:
        # Run PyInstaller
        cmd = [sys.executable, '-m', 'PyInstaller', str(SPEC_FILE), '--clean']
        print_info(f"  Command: {' '.join(cmd)}")
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            print_error("PyInstaller failed!")
            print(result.stdout)
            print(result.stderr)
            return False
        
        print_success("PyInstaller completed successfully")
        return True
    
    except Exception as e:
        print_error(f"Error running PyInstaller: {e}")
        return False
    
    finally:
        os.chdir(original_dir)

def verify_executable():
    """Verify that the executable was created."""
    print_info("Verifying executable...")
    
    exe_path = DIST_DIR / 'SecurePrintService.exe'
    
    if not exe_path.exists():
        print_error(f"Executable not found: {exe_path}")
        return False
    
    size_mb = exe_path.stat().st_size / (1024 * 1024)
    print_success(f"Executable created: {exe_path}")
    print_info(f"  Size: {size_mb:.2f} MB")
    
    return True

def main():
    """Main build process."""
    print_header("Secure Print Service - Build Script")
    
    # Step 1: Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Step 2: Clean previous builds
    clean_build()
    
    # Step 3: Run PyInstaller
    if not run_pyinstaller():
        print_error("\nBuild failed!")
        sys.exit(1)
    
    # Step 4: Verify executable
    if not verify_executable():
        print_error("\nBuild verification failed!")
        sys.exit(1)
    
    # Success
    print_header("Build Completed Successfully!")
    print_info("Executable location: dist/SecurePrintService.exe")
    print_info("\nNext steps:")
    print_info("  1. Test the executable: python build/test_exe.py")
    print_info("  2. Install on target machine: scripts/install_windows.ps1")
    print()


# Override printing helpers with clean ASCII versions (avoid encoding issues).
def print_success(msg):
    print(f"{Colors.GREEN}[OK] {msg}{Colors.END}")


def print_info(msg):
    print(f"{Colors.CYAN}[*] {msg}{Colors.END}")


def print_warning(msg):
    print(f"{Colors.YELLOW}[!] {msg}{Colors.END}")


def print_error(msg):
    print(f"{Colors.RED}[X] {msg}{Colors.END}")


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print_warning("\nBuild interrupted by user")
        sys.exit(1)
    except Exception as e:
        print_error(f"\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
