# CouchNight brand: `make all` rebuilds dist/ and docs/tokens.md; `make check` also proves
# the committed output is up to date (re-running yields no diff).
PYTHON ?= $(shell [ -x $(HOME)/couchnight/.venv/bin/python ] && echo $(HOME)/couchnight/.venv/bin/python || echo python3)
export PYTHON

.PHONY: all tokens assets check release-assets

all:
	tools/build_all.sh

tokens:
	$(PYTHON) tools/build_tokens.py

assets:
	$(PYTHON) tools/generate_assets.py

check: all
	@git diff --exit-code --stat -- dist docs || { echo "dist/ or docs/ is out of date: commit the rebuilt files" >&2; exit 1; }
	@test -z "$$(git status --porcelain -- dist docs)" || { git status --short -- dist docs; echo "untracked generated files" >&2; exit 1; }
	@echo "generated output is up to date"

# make release-assets TAG=v0.1.0  ->  out/couchnight-brand-dist-v0.1.0.tar.gz + out/SHA256SUMS
release-assets:
	tools/release_tarball.sh $(TAG) out
