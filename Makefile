.PHONY: run test compile verify

run:
	python -m robot_brain.cli

test:
	python -m pytest -q

compile:
	python3 -m compileall -q src tests

verify:
	python -m robot_brain.prompt_lint
	python3 -m compileall -q src tests
	python -m pytest -q
