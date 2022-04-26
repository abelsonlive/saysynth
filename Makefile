
clean:
	find . | grep -E "(__pycache__|\.pyc|\.pyo|\.egg-info)" | xargs rm -rf

test:
	pytest -vv

lint:
	black saymidi/*.py saymidi/*/*.py scripts/*.py tests/*.py *.py

build: clean
	pip install -e .

kill-say:
	pgrep say | xargs kill -9 