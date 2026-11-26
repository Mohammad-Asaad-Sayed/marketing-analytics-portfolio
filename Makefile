PYTHON ?= python3
VENV ?= .venv
PIP := $(VENV)/bin/pip
PY := $(VENV)/bin/python

.PHONY: setup all database enrich export dashboard presentation validate test app streamlit clean

setup:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

all: database enrich export dashboard presentation validate

database:
	$(PY) python/build_database.py

enrich:
	$(PY) python/customer_reviews_enrichment.py --validate

export:
	$(PY) python/export_powerbi.py

dashboard:
	$(PY) python/generate_dashboard_data.py

presentation:
	$(PY) python/generate_presentation.py

validate:
	$(PY) python/validate.py

test:
	$(PY) -m pytest tests -q

app: streamlit
streamlit:
	$(PY) -m streamlit run app.py

clean:
	rm -rf data/processed/* dashboard/data.js dashboard/data.json presentation/*.pptx
