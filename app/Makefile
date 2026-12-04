.PHONY: help test test-docker test-unit test-integration clean coverage

help:
	@echo "Available commands:"
	@echo "  make test          - Run all tests locally"
	@echo "  make test-docker   - Run tests in Docker"
	@echo "  make test-unit     - Run unit tests only"
	@echo "  make test-integration - Run integration tests"
	@echo "  make coverage      - Generate coverage report"
	@echo "  make clean         - Clean test artifacts"

test:
	@echo "Running tests..."
	@pytest tests/ -v --tb=short

test-docker:
	@echo "Running tests in Docker..."
	@docker-compose -f tests/docker-compose.yml up --abort-on-container-exit
	@docker-compose -f tests/docker-compose.yml down

test-unit:
	@pytest tests/test_text_utils.py tests/test_config_loader.py -v

test-integration:
	@pytest tests/test_integration.py -v

coverage:
	@pytest tests/ --cov=core --cov=utils --cov-report=html --cov-report=term
	@echo "Coverage report generated in htmlcov/index.html"

clean:
	@rm -rf .pytest_cache/
	@rm -rf htmlcov/
	@rm -rf .coverage
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete
