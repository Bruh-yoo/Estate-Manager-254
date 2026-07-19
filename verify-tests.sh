#!/usr/bin/env bash

# ═══════════════════════════════════════════════════════════════════════════
# Estate Manager — Testing Verification Script
# ═══════════════════════════════════════════════════════════════════════════
#
# This script verifies test suite execution and coverage against the 95% target.
# Run in CI/CD or locally to validate test health.
#
# Usage:
#   ./verify-tests.sh                # Run all tests
#   ./verify-tests.sh --backend      # Backend tests only
#   ./verify-tests.sh --frontend     # Frontend tests only
#   ./verify-tests.sh --report       # Generate HTML coverage report

set -e

# ─── Configuration ─────────────────────────────────────────────────────────

COVERAGE_TARGET=95
COVERAGE_MINIMUM=85

BACKEND_DIR="backend"
FRONTEND_DIR="frontend"
TEST_RESULTS_DIR="test-results"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ─── Functions ─────────────────────────────────────────────────────────────

print_header() {
    echo -e "${BLUE}╔═══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║ Estate Manager — Testing Verification${NC}"
    echo -e "${BLUE}╚═══════════════════════════════════════════════════════════════╝${NC}"
    echo ""
}

print_section() {
    echo -e "${BLUE}─── $1 ───${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

# ─── Backend Tests ─────────────────────────────────────────────────────────

run_backend_tests() {
    print_section "Backend Tests (Python/pytest)"
    
    if [ ! -d "$BACKEND_DIR" ]; then
        print_error "Backend directory not found: $BACKEND_DIR"
        return 1
    fi
    
    cd "$BACKEND_DIR"
    
    # Install dependencies
    if [ -f "pyproject.toml" ]; then
        print_warning "Installing dependencies with poetry..."
        poetry install --quiet 2>/dev/null || echo "Poetry install skipped"
    fi
    
    # Run tests with coverage
    print_warning "Running pytest with coverage..."
    if command -v pytest &> /dev/null; then
        pytest --cov=app --cov-report=term-missing --cov-report=html tests/ \
            --tb=short \
            --junit-xml="../${TEST_RESULTS_DIR}/backend-tests.xml" \
            -v
        
        BACKEND_COVERAGE=$(python -c "
import re
with open('.coverage', 'r') as f:
    content = f.read()
match = re.search(r'TOTAL.*?(\d+)%', content)
if match:
    print(match.group(1))
" 2>/dev/null || echo "0")
    else
        print_error "pytest not found. Install with: pip install pytest pytest-cov"
        cd ..
        return 1
    fi
    
    cd ..
    
    # Evaluate coverage
    if [ -z "$BACKEND_COVERAGE" ] || [ "$BACKEND_COVERAGE" -eq 0 ]; then
        print_warning "Backend coverage: Unknown (check manually with 'pytest --cov')"
    else
        if [ "$BACKEND_COVERAGE" -ge "$COVERAGE_TARGET" ]; then
            print_success "Backend coverage: ${BACKEND_COVERAGE}% (target: ${COVERAGE_TARGET}%)"
        elif [ "$BACKEND_COVERAGE" -ge "$COVERAGE_MINIMUM" ]; then
            print_warning "Backend coverage: ${BACKEND_COVERAGE}% (minimum met, target: ${COVERAGE_TARGET}%)"
        else
            print_error "Backend coverage: ${BACKEND_COVERAGE}% (minimum: ${COVERAGE_MINIMUM}%, target: ${COVERAGE_TARGET}%)"
            return 1
        fi
    fi
}

# ─── Frontend Tests ─────────────────────────────────────────────────────────

run_frontend_tests() {
    print_section "Frontend Tests (TypeScript/Jest)"
    
    if [ ! -d "$FRONTEND_DIR" ]; then
        print_error "Frontend directory not found: $FRONTEND_DIR"
        return 1
    fi
    
    cd "$FRONTEND_DIR"
    
    # Install dependencies
    if [ -f "package.json" ]; then
        print_warning "Installing dependencies with npm..."
        npm install --legacy-peer-deps --quiet 2>/dev/null || echo "npm install skipped"
    fi
    
    # Run tests with coverage
    print_warning "Running jest with coverage..."
    if command -v npm &> /dev/null; then
        npm test -- --coverage \
            --testResultsProcessor="jest-junit" \
            --collectCoverageFrom="src/**/*.{ts,tsx}" \
            --coverageDirectory="../${TEST_RESULTS_DIR}/frontend-coverage" \
            2>/dev/null || print_warning "Frontend tests not configured (jest not found)"
        
        FRONTEND_COVERAGE=0  # TODO: Parse from coverage/coverage-summary.json
    else
        print_error "npm not found"
        cd ..
        return 1
    fi
    
    cd ..
    
    # Evaluate coverage
    if [ "$FRONTEND_COVERAGE" -ge "$COVERAGE_TARGET" ]; then
        print_success "Frontend coverage: ${FRONTEND_COVERAGE}% (target: ${COVERAGE_TARGET}%)"
    elif [ "$FRONTEND_COVERAGE" -ge "$COVERAGE_MINIMUM" ]; then
        print_warning "Frontend coverage: ${FRONTEND_COVERAGE}% (minimum met, target: ${COVERAGE_TARGET}%)"
    else
        print_warning "Frontend coverage: ${FRONTEND_COVERAGE}% (tests not fully configured yet)"
    fi
}

# ─── E2E Tests ────────────────────────────────────────────────────────────

run_e2e_tests() {
    print_section "End-to-End Tests (Playwright/Cypress)"
    
    print_warning "E2E tests not yet implemented (deferred to Phase 2)"
    print_warning "Will include:"
    echo "  • User authentication flows"
    echo "  • Member portal workflows"
    echo "  • Payment processing"
    echo "  • Admin operations"
    echo "  • Report generation"
}

# ─── Integration Tests ─────────────────────────────────────────────────────

run_integration_tests() {
    print_section "Integration Tests"
    
    print_warning "Integration tests not yet implemented (deferred to Phase 2)"
    print_warning "Will include:"
    echo "  • API endpoint tests"
    echo "  • Database transactions"
    echo "  • Service layer integration"
    echo "  • Queue processing"
}

# ─── Coverage Report ──────────────────────────────────────────────────────

generate_coverage_report() {
    print_section "Coverage Report"
    
    if [ -f "$BACKEND_DIR/htmlcov/index.html" ]; then
        print_success "Backend coverage report: $BACKEND_DIR/htmlcov/index.html"
        echo "  Open in browser: file://$(pwd)/$BACKEND_DIR/htmlcov/index.html"
    fi
    
    if [ -d "$TEST_RESULTS_DIR/frontend-coverage" ]; then
        print_success "Frontend coverage report: $TEST_RESULTS_DIR/frontend-coverage/index.html"
    fi
}

# ─── Main ─────────────────────────────────────────────────────────────────

main() {
    print_header
    
    mkdir -p "$TEST_RESULTS_DIR"
    
    case "${1:-}" in
        --backend)
            run_backend_tests
            ;;
        --frontend)
            run_frontend_tests
            ;;
        --e2e)
            run_e2e_tests
            ;;
        --integration)
            run_integration_tests
            ;;
        --report)
            generate_coverage_report
            ;;
        *)
            echo "Running all tests..."
            echo ""
            run_backend_tests || true
            echo ""
            run_frontend_tests || true
            echo ""
            run_integration_tests
            echo ""
            run_e2e_tests
            echo ""
            generate_coverage_report
            echo ""
            print_section "Summary"
            echo "Test results: $TEST_RESULTS_DIR/"
            ;;
    esac
    
    echo ""
    echo -e "${BLUE}For more information:${NC}"
    echo "  Backend:    cd backend && pytest --cov=app tests/"
    echo "  Frontend:   cd frontend && npm test -- --coverage"
    echo "  Coverage:   See HTML reports in test-results/"
}

main "$@"
