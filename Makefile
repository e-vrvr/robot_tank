.PHONY: run test compile

run:
	python -m robot_brain.cli

test:
	python -m pytest -q

compile:
	python3 -m compileall -q src tests
