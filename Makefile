.PHONY: load ratios test report dashboard api clean

load:
	python -m src.etl.loader

ratios:
	python -m src.kpi.ratios

test:
	python -m pytest tests/ --html=reports/pytest_report.html --self-contained-html

report:
	python -m src.scripts.generate_reports

dashboard:
	python -m streamlit run src/dashboard/app.py

api:
	python -m uvicorn src.api.main:app --port 8000

clean:
	rmdir /S /Q __pycache__ 2>nul || echo.
	rmdir /S /Q .pytest_cache 2>nul || echo.
	del /Q reports\pytest_report.html 2>nul || echo.