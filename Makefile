
clean:
	find . | grep -E "(__pycache__|\.pyc|\.pyo|\.egg-info|dist)" | xargs rm -rf

test:
	pytest -vv

lint:
	black saysynth/*.py saysynth/*/*.py scripts/*.py tests/*.py *.py

build: clean
	pip install -e .

kill-say:
	pgrep say | xargs kill -9 

pypi: clean
	python setup.py sdist
	twine upload dist/*