.PHONY: test test-js test-python test-go test-rust test-java test-c test-xu test-c-asan bench clean

test: test-js test-python test-go test-rust test-java test-c test-xu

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

test-xu:
	$(MAKE) -C xu test

test-c-asan:
	$(MAKE) -C c test-asan

bench:
	python3 bench/run_bench.py

clean:
	$(MAKE) -C c clean
	$(MAKE) -C java clean
	$(MAKE) -C xu clean
	rm -rf rust/target
	find python \( -name '__pycache__' -o -name '.pytest_cache' -o -name '*.egg-info' \) -exec rm -rf {} +

.PHONY: site site-serve
site:
	python3 ../xulang-org/site-kit/build.py --repo . --output site/dist
site-serve: site
	python3 -m http.server 8090 --bind 127.0.0.1 --directory site/dist
