# Installs prek, which runs the hooks in .pre-commit-config.yaml, and the git
# hook that runs them on each commit. prek and the uv that it builds the hook
# environments with come from the hash-pinned requirements/prek.txt, so they
# are the releases that the Lint workflow runs.
.PHONY: init
init:
	pip install --upgrade pip
	pip install --require-hashes -r requirements/prek.txt
	prek install
