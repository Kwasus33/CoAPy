IMAGE_NAME = coapy-server
PORT = 5683

.PHONY: help
help:
	@echo "Available commands:"
	@echo "  make setup        - Install dependencies using uv"
	@echo "  make run          - Run the CoAP server locally"
	@echo "  make run-client   - Run the test client script"
	@echo "  make lint         - Run code quality checks (ruff & mypy)"
	@echo "  make test         - Run tests (pytest)"
	@echo "  make docker-build - Build the Docker image"
	@echo "  make docker-run   - Run the server in a Docker container"
	@echo "  make clean        - Remove temporary files and caches"

# --- Development ---

.PHONY: setup
setup:
	uv sync

.PHONY: run
run:
	uv run python -m src.main

.PHONY: run-client
run-client:
	uv run python tests/integration/manual_tests/client_script_get.py
	uv run python tests/integration/manual_tests/client_script_post.py
	uv run python tests/integration/manual_tests/client_script_put.py
	uv run python tests/integration/manual_tests/client_script_delete.py
	uv run python tests/integration/manual_tests/client_script_not_found.py
	uv run python tests/integration/manual_tests/client_script_method_not_allowed.py

.PHONY: run-client-get
run-client-get:
	uv run python tests/integration/manual_tests/client_script_get.py

.PHONY: run-client-post
run-client-post:
	uv run python tests/integration/manual_tests/client_script_post.py

.PHONY: stress-test
stress-test:
	uv run python tests/integration/stress_test.py

.PHONY: run-client-get
run-client-get:
	uv run python -m tests.integration.client_script_get

.PHONY: run-client-post
run-client-post:
	uv run python -m tests.integration.client_script_post

.PHONY: stress-test
stress-test:
	uv run python -m tests.integration.stress_test
# --- Quality Control ---

.PHONY: lint
lint:
	@echo "Running Ruff (Linter)..."
	uv run ruff check src/
	@echo "Running Mypy (Type Checker)..."
	uv run mypy src/

.PHONY: format
format:
	uv run ruff format src/

.PHONY: test
test:
	uv run pytest tests/

# --- Docker ---

.PHONY: docker-build
docker-build:
	docker build -t $(IMAGE_NAME) .

.PHONY: docker-run
docker-run:
	docker run -d --rm -p $(PORT):$(PORT)/udp --name $(IMAGE_NAME)_inst $(IMAGE_NAME)
	@echo "Server is running in background. To see logs: docker logs -f $(IMAGE_NAME)_inst"

.PHONY: docker-stop
docker-stop:
	docker stop $(IMAGE_NAME)_inst

# --- Cleanup ---

.PHONY: clean
clean:
	rm -rf .venv
	rm -rf .pytest_cache
	rm -rf .mypy_cache
	rm -rf .ruff_cache
	rm -rf __pycache__
	find . -type d -name "__pycache__" -exec rm -rf {} +