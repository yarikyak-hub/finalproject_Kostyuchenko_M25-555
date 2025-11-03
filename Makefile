# Makefile

project:
	poetry run project

build:
	poetry build

publish:
	poetry publish

package-install:
	pip install dist/*.whl

.PHONY: install test run lint clean

install:
	poetry install

test:
	poetry run pytest

run:
	poetry run python main.py $(filter-out $@,$(MAKECMDGOALS))

lint:
	poetry run ruff check .

fix:
	poetry run ruff check --fix .

format:
	poetry run ruff format .

clean:
	rm -rf __pycache__
	rm -rf .pytest_cache
	rm -rf *.log
	rm -rf .ruff_cache

%:
	@:
