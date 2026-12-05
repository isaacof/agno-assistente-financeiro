.PHONY: setup check test demo ingest run ui

setup:
	python3 -m venv .venv
	.venv/bin/pip install -e ".[dev,google]"

setup-web:
	.venv/bin/pip install -e ".[web]"

check:
	.venv/bin/python -m app.main --check

test:
	.venv/bin/python -m pytest -q

demo:
	.venv/bin/python scripts/demo.py

ingest:
	.venv/bin/python -m app.main --ingest

run:
	.venv/bin/python -m app.main --interativo

ui:
	.venv/bin/python -m app.ui
