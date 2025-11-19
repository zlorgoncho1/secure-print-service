#!/bin/bash
# Run tests with coverage for Secure Print Service

echo "========================================"
echo "Running Tests with Coverage"
echo "========================================"
echo

# Install pytest-cov if needed
python3 -m pip install pytest-cov --quiet

# Run tests with coverage
python3 -m pytest tests/ \
    --cov=src \
    --cov-report=html \
    --cov-report=term \
    --cov-report=xml \
    --cov-fail-under=70 \
    -v

if [ $? -ne 0 ]; then
    echo
    echo "Tests or coverage check failed!"
    echo "Coverage may be below 70% or some tests failed"
    exit 1
fi

echo
echo "========================================"
echo "All tests passed! Coverage >= 70%"
echo "========================================"
echo
echo "HTML report: htmlcov/index.html"
echo "XML report: coverage.xml"
echo
