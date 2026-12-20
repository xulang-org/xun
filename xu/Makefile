XU ?= $(shell command -v xu 2>/dev/null || echo ../../xu/bin/xu)

.PHONY: test clean

test:
	$(XU) build test -o xun_test
	./xun_test ..

clean:
	rm -f xun_test
