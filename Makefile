
# clean:
# 	find . | grep -E "(__pycache__|\.pyc|\.pyo|\.egg-info|dist)" | xargs rm -rf

test:
	pytest -vv

lint:
	black saysynth/*.py saysynth/*/*.py scripts/*.py tests/*.py *.py

doc:
	rm -rf public/
	pdoc --html . --force -o public/
	mv public/saysynth/* public/
	rm -rf html/saysynth

build:
	pip install -e .

stop:
	pgrep say | xargs kill -9 

pypi:
	rm -rf dist || true
	python setup.py sdist
	twine upload dist/*