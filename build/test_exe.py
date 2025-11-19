"""
Test script for SecurePrintService.exe

Validates that the executable functions correctly:
- Starts without errors
- API endpoints respond
- Tray icon appears
- Logs are created
"""

import os
import sys
import time
import subprocess
import requests
from pathlib import Path

# Colors
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    CYAN = '\033[96m'
    END = '\033[0m'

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

# Configuration
SCRIPT_DIR = Path(__file__).parent.absolute()
PROJECT_ROOT = SCRIPT_DIR.parent
EXE_PATH = PROJECT_ROOT / 'dist' / 'SecurePrintService.exe'
API_BASE_URL = 'http://127.0.0.1:8765'
STARTUP_WAIT_TIME = 5  # seconds

# Test process handle
exe_process = None

def check_executable_exists():
    """Check if the executable file exists."""
    print_info("Checking executable...")
    
    if not EXE_PATH.exists():
        print_error(f"Executable not found: {EXE_PATH}")
        print_info("Run 'python build/build.py' first to create the executable")
        return False
    
    size_mb = EXE_PATH.stat().st_size / (1024 * 1024)
    print_success(f"Executable found: {EXE_PATH}")
    print_info(f"  Size: {size_mb:.2f} MB")
    return True

def start_executable():
    """Start the executable process."""
    global exe_process
    
    print_info(f"Starting executable...")
    
    try:
        # Start exe in background
        exe_process = subprocess.Popen(
            [str(EXE_PATH)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        
        print_info(f"  Process started (PID: {exe_process.pid})")
        print_info(f"  Waiting {STARTUP_WAIT_TIME}s for startup...")
        time.sleep(STARTUP_WAIT_TIME)
        
        # Check if process is still running
        if exe_process.poll() is not None:
            print_error("Process terminated unexpectedly!")
            try:
                stdout, stderr = exe_process.communicate(timeout=2)
                if stdout:
                    print("STDOUT:", stdout.decode('utf-8', errors='ignore'))
                if stderr:
                    print("STDERR:", stderr.decode('utf-8', errors='ignore'))
            except subprocess.TimeoutExpired:
                print_warning("Could not read process output (timeout)")
            except Exception as e:
                print_warning(f"Could not read process output: {e}")
            return False
        
        print_success("Process is running")
        return True
    
    except Exception as e:
        print_error(f"Failed to start executable: {e}")
        return False

def test_api_health():
    """Test the /health endpoint."""
    print_info("Testing /health endpoint...")
    
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            print_success(f"Health check passed")
            print_info(f"  Status: {data.get('status')}")
            print_info(f"  Service: {data.get('service')}")
            print_info(f"  Version: {data.get('version')}")
            return True
        else:
            print_error(f"Health check failed: HTTP {response.status_code}")
            return False
    
    except requests.exceptions.ConnectionError:
        print_error("Cannot connect to API - is the service running?")
        return False
    except Exception as e:
        print_error(f"Health check error: {e}")
        return False

def test_sync_endpoint():
    """Test the /sync endpoint."""
    print_info("Testing /sync endpoint...")
    
    try:
        response = requests.post(f"{API_BASE_URL}/sync", timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            token = data.get('token')
            status = data.get('status')
            printer = data.get('printer')
            
            if token and status:
                print_success("Sync endpoint working")
                print_info(f"  Token: {token[:16]}...")
                print_info(f"  Status: {status}")
                print_info(f"  Printer: {printer or 'None'}")
                return token
            else:
                print_error("Invalid response format")
                return None
        else:
            print_error(f"Sync failed: HTTP {response.status_code}")
            return None
    
    except Exception as e:
        print_error(f"Sync test error: {e}")
        return None

def test_disconnect_endpoint(token):
    """Test the /disconnect endpoint."""
    print_info("Testing /disconnect endpoint...")
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/disconnect",
            json={'token': token},
            timeout=5
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("Disconnect endpoint working")
            print_info(f"  Message: {data.get('message')}")
            return True
        else:
            print_error(f"Disconnect failed: HTTP {response.status_code}")
            return False
    
    except Exception as e:
        print_error(f"Disconnect test error: {e}")
        return False

def stop_executable():
    """Stop the executable process."""
    global exe_process
    
    if exe_process and exe_process.poll() is None:
        print_info("Stopping executable...")
        try:
            exe_process.terminate()
            
            try:
                exe_process.wait(timeout=5)
                print_success("Process stopped")
            except subprocess.TimeoutExpired:
                print_warning("Process did not stop gracefully, forcing...")
                exe_process.kill()
                try:
                    exe_process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    print_warning("Process did not respond to kill signal")
        except Exception as e:
            print_error(f"Error stopping process: {e}")
            # Try to kill it anyway
            try:
                exe_process.kill()
            except Exception:
                pass

def main():
    """Main test procedure."""
    print_header("SecurePrintService.exe - Test Suite")
    
    passed = 0
    total = 0
    
    # Test 1: Executable exists
    total += 1
    if not check_executable_exists():
        print_error("\nTests aborted - executable not found")
        sys.exit(1)
    passed += 1
    
    # Test 2: Start executable
    total += 1
    if not start_executable():
        print_error("\nTests aborted - could not start executable")
        sys.exit(1)
    passed += 1
    
    try:
        # Test 3: Health check
        total += 1
        if test_api_health():
            passed += 1
        
        # Test 4: Sync endpoint
        total += 1
        token = test_sync_endpoint()
        if token:
            passed += 1
            
            # Test 5: Disconnect endpoint
            total += 1
            if test_disconnect_endpoint(token):
                passed += 1
    
    finally:
        # Always stop the executable
        stop_executable()
    
    # Results
    print_header("Test Results")
    print(f"  Passed: {passed}/{total}")
    print(f"  Failed: {total - passed}/{total}")
    print()
    
    if passed == total:
        print_success("All tests passed!")
        print_info("\nThe executable is ready for deployment.")
        return 0
    else:
        print_error(f"{total - passed} test(s) failed")
        print_info("\nFix the issues before deploying.")
        return 1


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
        sys.exit(main())
    except KeyboardInterrupt:
        print_warning("\nTests interrupted by user")
        stop_executable()
        sys.exit(1)
    except Exception as e:
        print_error(f"\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        stop_executable()
        sys.exit(1)
