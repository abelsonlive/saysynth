
clean:
	find . | grep -E "(__pycache__|\.pyc|\.pyo|\.egg-info)" | xargs rm -rf
	rm -rf build/ dist/


install: ## install the library for local development
	uv sync --dev

test: ## run tests via pytest
	uv run pytest -vv

lint: ## run linter and formatter
	uv run ruff check --fix saysynth/ tests/
	uv run ruff format saysynth/ tests/

docs-html: ## access sphinx commans
	uv run pdoc --search -t docs/template -d google --logo /assets/img/logo-color.png --logo-link / --favicon /assets/img/spiral.png  saysynth -o ./public
	cp -R assets/ public/assets

docs-view: ## view docs in a local server
	cd public && python -m http.server 3030

build: clean
	uv build

# To avoid entering token each time, add to ~/.zshrc:
# export TWINE_USERNAME=__token__
# export TWINE_PASSWORD=pypi-YourActualTokenHere
publish: build
	uv run twine upload dist/*

classify_phonemes:  ## run the phoneme classification program
	uv run python scripts/classify_phonemes.py

profile:
	uv run python -m cProfile -s tottime saysynth/cli/__main__.py
