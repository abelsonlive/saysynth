
# clean:
# 	find . | grep -E "(__pycache__|\.pyc|\.pyo|\.egg-info|dist)" | xargs rm -rf

test: ## run tests via pytest
	pytest -vv


docs-html: ## access sphinx commans
	pdoc --search -t docs/template -d google --logo /assets/img/logo-color.png --favicon /assets/img/sun.svg  saysynth -o docs/html
	cp -R assets/ docs/html/assets

docs-view: ## view docs in a local server

	cd docs/html && python -m http.server 3030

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