
install:  ## install the library for local development
	pip install -r requirements-dev.txt -r requirements.txt
	pip install -e .

test: ## run tests via pytest
	pytest -vv

docs-html: ## access sphinx commans
	pdoc --search -t docs/template -d google --logo /assets/img/logo-color.png --logo-link / --favicon /assets/img/sun.svg  saysynth -o docs/html
	cp -R assets/ docs/html/assets

docs-view: ## view docs in a local server
	cd docs/html && python -m http.server 3030

pypi:  ## push code to pypi
	rm -rf dist || true
	python setup.py sdist
	twine upload dist/*

brew: ## update the homebrew formula
	poet -f saysynth > Formula/saysynth.rb

classify_phonemes:  ## run the phoneme classification program
	./scripts/classify_phonemes.py