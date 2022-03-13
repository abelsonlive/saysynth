
test:
	pytest -vv

lint:
	black saymidi/*/*.py scripts/*.py tests/*.py *.py