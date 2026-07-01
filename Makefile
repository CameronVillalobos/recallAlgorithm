.PHONY: test bench seed run

test:
	python3 -m pytest -v tests/

bench:
	python3 benchmark.py

seed:
	python3 seed.py

run:
	python3 main.py due
