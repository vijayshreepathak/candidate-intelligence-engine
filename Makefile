.PHONY: install dev lint format typecheck test test-cov benchmark run clean docker

install:
	pip install -e .

dev:
	pip install -e ".[dev]"
	pre-commit install

lint:
	ruff check src tests
	black --check src tests

format:
	ruff check --fix src tests
	black src tests

typecheck:
	mypy src

test:
	pytest tests/unit tests/integration -x

test-cov:
	pytest tests/ --cov=candidate_transformer --cov-report=term-missing --cov-report=html

test-golden:
	pytest tests/golden -v

benchmark:
	transform benchmark --inputs examples/sample_inputs --config examples/configs/default.json

run:
	transform run --inputs examples/sample_inputs --config examples/configs/default.json --output examples/sample_outputs/default_output.json

validate:
	transform validate --config examples/configs/default.json

explain:
	transform explain --inputs examples/sample_inputs --config examples/configs/default.json

visualize:
	transform visualize --inputs examples/sample_inputs --config examples/configs/default.json

ci: lint typecheck test test-golden

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov dist build *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

docker:
	docker build -t candidate-transformer:latest .

docker-run:
	docker run --rm -v $(PWD)/examples:/app/examples candidate-transformer:latest run \
		--inputs /app/examples/sample_inputs \
		--config /app/examples/configs/default.json \
		--output /app/examples/sample_outputs/docker_output.json
