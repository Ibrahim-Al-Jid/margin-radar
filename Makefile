.PHONY: install data test analyze dashboard demo clean

install:
	python3 -m pip install -r requirements-dev.txt

data:
	python3 -m margin_radar.cli fetch-data

test:
	python3 -m pytest -q

analyze:
	python3 -m margin_radar.cli analyze

dashboard:
	python3 -m margin_radar.cli dashboard

demo:
	bash scripts/demo.sh

clean:
	rm -rf reports/dashboard.html .pytest_cache **/__pycache__
