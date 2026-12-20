.PHONY: test test-asan clean

CFLAGS = -std=c11 -Wall -Wextra -O0 -g
ASAN_CFLAGS = -std=c11 -Wall -Wextra -O2 -g -fsanitize=address,undefined -fno-omit-frame-pointer

test: xun_test
	./xun_test ..

test-asan: xun_test_asan
	./xun_test_asan ..

xun_test: xun.c xun.h xun_test.c
	$(CC) $(CFLAGS) -o xun_test xun.c xun_test.c

xun_test_asan: xun.c xun.h xun_test.c
	$(CC) $(ASAN_CFLAGS) -o xun_test_asan xun.c xun_test.c

clean:
	rm -f xun_test xun_test_asan *.o
