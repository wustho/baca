.PHONY: tests format lint console debug publish typecheck lock

tests:
	uv run pytest tests

format:
	uv run ruff check --fix src tests
	uv run ruff format src tests

lint:
	uv run ruff check src tests

console:
	@uv run textual console

debug:
	@uv run textual run --dev tools/debug.py:Baca

publish:
	uv build
	uv publish

typecheck:
	uv run ty check src

lock:
	uv lock --upgrade
