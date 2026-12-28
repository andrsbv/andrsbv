CFLAGS ?= -O2 -Wall -Wextra
GO ?= go

BSSL_REV = f24cd3cd5e22fcfda0080cfe2da127db5b26e8d3

.PHONY: all clean check-boringssl roundtrip
all: build/aws-lc build/openssl build/go

roundtrip: all build/boringssl

check-boringssl:
	test "$$(git -C "$(BSSL_SRC)" rev-parse HEAD)" = "$(BSSL_REV)"
	git -C "$(BSSL_SRC)" diff --quiet HEAD --

build/boringssl: bridge.c $(BSSL_BUILD)/libcrypto.a | build check-boringssl
	$(CC) $(CFLAGS) -DEXPECT_BORINGSSL -I"$(BSSL_SRC)/include" $< "$(BSSL_BUILD)/libcrypto.a" -lstdc++ -lpthread -o $@

build:
	mkdir -p build

build/aws-lc: bridge.c $(AWSLC_BUILD)/crypto/libcrypto.a | build
	$(CC) $(CFLAGS) -DEXPECT_AWSLC -I"$(AWSLC_SRC)/include" $< "$(AWSLC_BUILD)/crypto/libcrypto.a" -lpthread -ldl -o $@

build/openssl: bridge.c | build
	$(CC) $(CFLAGS) $< -lcrypto -o $@

build/go: bridge.go | build
	$(GO) build -trimpath -o $@ $<

clean:
	rm -f build/aws-lc build/openssl build/go build/boringssl
