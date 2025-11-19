@echo off
REM Run tests with coverage for Secure Print Service

echo ========================================
echo Running Tests with Coverage
echo ========================================
echo.

REM Install pytest-cov if needed
python -m pip install pytest-cov --quiet

REM Run tests with coverage
python -m pytest tests/ ^
    --cov=src ^
    --cov-report=html ^
    --cov-report=term ^
    --cov-report=xml ^
    --cov-fail-under=70 ^
    -v

if %errorLevel% neq 0 (
    echo.
    echo Tests or coverage check failed!
    echo Coverage may be below 70%% or some tests failed
    pause
    exit /b 1
)

echo.
echo ========================================
echo All tests passed! Coverage >= 70%%
echo ========================================
echo.
echo HTML report: htmlcov\index.html
echo XML report: coverage.xml
echo.
pause
