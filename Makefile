.PHONY: load ratios test report dashboard api clean

load:
	python -m src.etl.loader

ratios:
	@echo "Ratio calculation script placeholder (Sprint 2)"

test:
	pytest tests/

report:
	@echo "PDF reporting script placeholder"

dashboard:
	@echo "Streamlit dashboard placeholder"

api:
	@echo "FastAPI server placeholder"

clean:
	rm -f data/nifty100.db
	rm -rf output/*.csv
	rm -rf .pytest_cache
	rm -rf tests/__pycache__
	rm -rf src/etl/__pycache__