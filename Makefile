.PHONY: setup check test demo ingest run

setup:
	python3 -m venv .venv
	.venv/bin/pip install -e ".[dev,google]"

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
