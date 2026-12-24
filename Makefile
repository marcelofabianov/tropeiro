# The Makefile orchestrates; scripts/ implements.

BIN := .venv/bin
PYTHON_FILES := tropeiro tests scripts/tropeiro scripts/generate_screenshots.py
SHELL_FILES := $(wildcard scripts/*.sh .githooks/*)

.DEFAULT_GOAL := help
.PHONY: help setup install run fmt lint test-unit test-integration test-e2e test cover check screenshots

help: ## Show the available targets
	@awk 'BEGIN { FS = ":.*## " } /^[a-z0-9-]+:.*## / { printf "  %-18s %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

setup: ## Install the development tools in .venv and enable the git hooks
	@scripts/setup.sh

install: ## Add the application to the GNOME menu
	@scripts/install-shortcut.sh

run: ## Open the application
	@scripts/tropeiro

fmt: ## Format the code
	@$(BIN)/ruff check --quiet --fix $(PYTHON_FILES) || true
	@$(BIN)/ruff format --quiet $(PYTHON_FILES)

lint: ## Check format, code and scripts
	@$(BIN)/ruff format --quiet --check $(PYTHON_FILES)
	@$(BIN)/ruff check --quiet $(PYTHON_FILES)
	@shellcheck $(SHELL_FILES)

test-unit: ## Test the rules, without windows
	@scripts/test.sh unit

test-integration: ## Test the windows with a temporary service and a fake API
	@scripts/test.sh integration 10

test-e2e: ## Test with the agents installed on this computer
	@scripts/test.sh e2e 3

test: ## Run every test, in parallel
	@$(MAKE) --no-print-directory -j3 test-unit test-integration test-e2e

cover: ## Run every test and require the minimum coverage
	@$(BIN)/coverage erase
	@$(MAKE) --no-print-directory test
	@$(BIN)/coverage combine --quiet
	@$(BIN)/coverage report

check: lint cover ## Everything that a push requires

screenshots: ## Rebuild the images of GUIA.md with invented data
	@$(BIN)/python -B scripts/generate_screenshots.py
