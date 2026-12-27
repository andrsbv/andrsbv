CFLAGS ?= -O2 -Wall -Wextra
GO ?= go

.PHONY: all clean
all: build/aws-lc build/openssl build/go

build:
	mkdir -p build

build/aws-lc: bridge.c $(AWSLC_BUILD)/crypto/libcrypto.a | build
	$(CC) $(CFLAGS) -DEXPECT_AWSLC -I"$(AWSLC_SRC)/include" $< "$(AWSLC_BUILD)/crypto/libcrypto.a" -lpthread -ldl -o $@

build/openssl: bridge.c | build
	$(CC) $(CFLAGS) $< -lcrypto -o $@

build/go: bridge.go | build
	$(GO) build -trimpath -o $@ $<

clean:
	rm -f build/aws-lc build/openssl build/go
