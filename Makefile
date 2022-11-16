
# clean:
# 	find . | grep -E "(__pycache__|\.pyc|\.pyo|\.egg-info|dist)" | xargs rm -rf

test: ## run tests via pytest
	pytest -vv

docs-api: ## automatically generate API documentation via sphinx
	sphinx-apidoc -f -o docs/source saysynth


docs-html: ## access sphinx commans
	$(MAKE) -C docs html

docs-view: ## view docs in a local server

	cd docs/build/html && python -m http.server 3030

lint:

	find . -name "*.py" -not -path "./.venv/*" | xargs black --line-length 79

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


brew: ## update the homebrew formula
	poet -f saysynth > Formula/saysynth.rb