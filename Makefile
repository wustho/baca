.PHONY: tests format console debug publish typecheck lock

tests:
	uv run pytest tests

format:
	uv run isort src
	uv run black src

console:
	@uv run textual console

debug:
	@uv run textual run --dev tools/debug.py:Baca

publish:
	uv build
	uv publish

typecheck:
	uvx pyright src

lock:
	uv lock --upgrade
