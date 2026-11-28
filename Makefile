.PHONY: test test-js test-python test-go test-rust test-java test-c clean

test: test-js test-python test-go test-rust test-java test-c

test-js:
	cd javascript && npm test

test-python:
	cd python && if python3 -m pytest --version >/dev/null 2>&1; then PYTHONPATH=src python3 -m pytest; else PYTHONPATH=src python3 -m unittest discover -s tests; fi

test-go:
	cd go && go vet ./... && go test ./...

test-rust:
	cd rust && cargo test

test-java:
	$(MAKE) -C java test

test-c:
	$(MAKE) -C c test

clean:
	$(MAKE) -C c clean
	$(MAKE) -C java clean
	rm -rf rust/target
	find python \( -name '__pycache__' -o -name '.pytest_cache' -o -name '*.egg-info' \) -exec rm -rf {} +
