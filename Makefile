
# clean:
# 	find . | grep -E "(__pycache__|\.pyc|\.pyo|\.egg-info|dist)" | xargs rm -rf

test:
	pytest -vv
	./scripts/test_cli.sh

lint:
	black saysynth/*.py saysynth/*/*.py scripts/*.py tests/*.py *.py

doc:
	rm -rf public/ || true
	pdoc --html saysynth/ --force --template-dir pdoc/ -o public/
	mv public/saysynth/* public/
	rm -rf html/saysynth

viewdoc:
	cd public/ && python -m http.server 3030

install:
	pip install -r requirements-dev.txt -r requirements.txt
	pip install -e .

stop:
	pgrep say | xargs kill -9 

pypi:
	rm -rf dist || true
	python setup.py sdist
	twine upload dist/*

classify_phonemes:
	./scripts/classify_phonemes.py