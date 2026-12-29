RUN = uv run --no-sync
PY = $(RUN) python
export PYGAME_HIDE_SUPPORT_PROMPT = 1

.PHONY: install-dev play check build
install-dev:
	uv sync --locked --python 3.13 --group art

play:
	$(PY) run.py

check:
	$(RUN) ruff check echo tests run.py package_game.py tools
	$(RUN) mypy echo tests run.py package_game.py tools
	$(PY) -m pytest -q

build: check
	$(RUN) python package_game.py
