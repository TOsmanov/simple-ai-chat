#!/bin/bash
# Run all tests for Simple AI Chat

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test results tracking
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}   Simple AI Chat - Test Suite${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# Function to run a test file
run_test_file() {
    local test_file=$1
    local test_name=$(basename "$test_file" .py)
    
    echo -e "${YELLOW}Running: $test_name${NC}"
    
    if pytest "$test_file" -v --tb=short --cov=core --cov=utils --cov-report=term-missing; then
        echo -e "${GREEN}✓ $test_name passed${NC}"
        ((PASSED_TESTS++))
    else
        echo -e "${RED}✗ $test_name failed${NC}"
        ((FAILED_TESTS++))
    fi
    ((TOTAL_TESTS++))
    echo ""
}

# Run all test files
run_test_file "tests/test_text_utils.py"
run_test_file "tests/test_config_loader.py"
run_test_file "tests/test_chat_session.py"
run_test_file "tests/test_model_manager.py"
run_test_file "tests/test_integration.py"

# Print summary
echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}           Test Summary${NC}"
echo -e "${BLUE}========================================${NC}"
echo -e "Total tests: ${YELLOW}$TOTAL_TESTS${NC}"
echo -e "Passed: ${GREEN}$PASSED_TESTS${NC}"
echo -e "Failed: ${RED}$FAILED_TESTS${NC}"
echo ""

# Generate coverage report
echo -e "${BLUE}Generating coverage report...${NC}"
pytest tests/ --cov=core --cov=utils --cov-report=html --cov-report=term
echo -e "${GREEN}Coverage report generated in htmlcov/index.html${NC}"

# Exit with error if any test failed
if [ $FAILED_TESTS -gt 0 ]; then
    echo -e "${RED}Some tests failed!${NC}"
    exit 1
else
    echo -e "${GREEN}All tests passed!${NC}"
    exit 0
fi
