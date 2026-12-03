PYTHON ?= python

.PHONY: test lint typecheck eval demo cov replay

test:
	$(PYTHON) -m pytest -q -x --maxfail=3 -p no:cacheprovider --timeout=120

lint:
	$(PYTHON) -m ruff check . --fix

typecheck:
	$(PYTHON) -m mypy paisaback

eval:
	$(PYTHON) scripts/run_eval.py

demo:
	$(PYTHON) scripts/generate_data.py --seed 42 --rows 700
	$(PYTHON) scripts/replay_batch.py --seed 42
	$(PYTHON) -m streamlit run paisaback/dashboard/app.py

replay:
	$(PYTHON) scripts/replay_batch.py --seed 42

cov:
	$(PYTHON) -m pytest -q --cov=paisaback.policy --cov=paisaback.guardrails --cov-report=term-missing -x --maxfail=3 --timeout=120
