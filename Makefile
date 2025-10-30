
install: ## install the library for local development
	uv sync
	uv sync --extra dev

test: ## run tests via pytest
	uv run pytest -vv

docs-html: ## access sphinx commans
	uv run pdoc --search -t docs/template -d google --logo /assets/img/logo-color.png --logo-link / --favicon /assets/img/spiral.png  saysynth -o ./public
	cp -R assets/ public/assets

docs-view: ## view docs in a local server
	cd public && python -m http.server 3030

pypi:  ## push code to pypi
	rm -rf dist || true
	python setup.py sdist
	uv run twine upload dist/*

classify_phonemes:  ## run the phoneme classification program
	uv run python scripts/classify_phonemes.py
