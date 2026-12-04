.PHONY: help install run test lint typecheck validate docker-build docker-run tf-fmt tf-validate clean

PYTHON ?= python
IMAGE_NAME ?= clouddeploy
IMAGE_TAG ?= local

help:
	@echo "CloudDeploy — Available Targets"
	@echo "  make install       Install runtime and dev dependencies"
	@echo "  make run           Start FastAPI locally with auto-reload"
	@echo "  make test          Run pytest suite with coverage"
	@echo "  make lint          Run Ruff linter and format check"
	@echo "  make typecheck     Run Mypy static type analysis"
	@echo "  make validate      Run YAML syntax and secret hygiene checks"
	@echo "  make docker-build  Build Docker image"
	@echo "  make docker-run    Run container on port 8000"
	@echo "  make tf-fmt        Check Terraform formatting"
	@echo "  make tf-validate   Validate Terraform configuration"

install:
	$(PYTHON) -m pip install -r requirements-dev.txt

run:
	uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

test:
	pytest --cov=app --cov-report=term-missing

lint:
	ruff check app tests scripts
	ruff format --check app tests scripts

typecheck:
	mypy app tests

validate:
	$(PYTHON) scripts/validate_repo.py

docker-build:
	docker build --build-arg GIT_SHA=$(IMAGE_TAG) -t $(IMAGE_NAME):$(IMAGE_TAG) .

docker-run:
	docker run --rm -p 8000:8000 --name clouddeploy-local $(IMAGE_NAME):$(IMAGE_TAG)

tf-fmt:
	terraform fmt -check -recursive terraform

tf-validate:
	terraform -chdir=terraform init -backend=false
	terraform -chdir=terraform validate

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage data
