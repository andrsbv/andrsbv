// Single-use TLS server for probe.go. No listener, addresses or client
// credentials here. The parent passes one accepted loopback socket as fd 3.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>

#include <openssl/err.h>
#include <openssl/pem.h>
#include <openssl/ssl.h>
#include <openssl/ssl3.h>

#if defined(EXPECT_BORINGSSL) != defined(OPENSSL_IS_BORINGSSL)
#error "Unexpected TLS library headers"
#endif

static void check(bool ok, const char *step) {
  if (!ok) {
    std::fprintf(stderr, "TLS peer failed at %s\n", step);
    ERR_print_errors_fp(stderr);
    std::exit(1);
  }
}

struct Flight {
  size_t first_bytes = 0;
  int hellos = 0;
};

// Both libraries report complete handshake messages separately from TLS
// record headers. Only include headers up to the initial ClientHello.
static void observe(int writing, int, int type, const void *data, size_t size,
                    SSL *, void *arg) {
  if (writing || !size) return;
  auto &flight = *static_cast<Flight *>(arg);
  if (type == SSL3_RT_HEADER && !flight.hellos) flight.first_bytes += size;
  if (type == SSL3_RT_HANDSHAKE &&
      *static_cast<const unsigned char *>(data) == SSL3_MT_CLIENT_HELLO) {
    if (++flight.hellos == 1) flight.first_bytes += size;
  }
}

int main(int argc, char **argv) {
#ifndef OPENSSL_IS_BORINGSSL
  if (argc == 2 && !std::strcmp(argv[1], "--version")) {
    std::puts(OpenSSL_version(OPENSSL_VERSION));
    return 0;
  }
#endif
  check(argc == 3, "expected certificate and group list");
  SSL_CTX *ctx = SSL_CTX_new(TLS_method());
  check(ctx != nullptr, "TLS context");
  check(SSL_CTX_set_min_proto_version(ctx, TLS1_3_VERSION) == 1 &&
            SSL_CTX_set_max_proto_version(ctx, TLS1_3_VERSION) == 1,
        "TLS 1.3");
  check(SSL_CTX_set1_groups_list(ctx, argv[2]) == 1, "server groups");
  check(SSL_CTX_use_certificate_file(ctx, argv[1], SSL_FILETYPE_PEM) == 1,
        "test certificate");
  EVP_PKEY *key = PEM_read_PrivateKey(stdin, nullptr, nullptr, nullptr);
  check(key && SSL_CTX_use_PrivateKey(ctx, key) == 1, "ephemeral test key");
  EVP_PKEY_free(key);
  Flight flight;
  SSL_CTX_set_msg_callback(ctx, observe);
  SSL_CTX_set_msg_callback_arg(ctx, &flight);

  SSL *ssl = SSL_new(ctx);
  check(ssl && SSL_set_fd(ssl, 3) == 1, "socket");
  check(SSL_accept(ssl) == 1, "handshake");
#ifdef OPENSSL_IS_BORINGSSL
  const char *group = SSL_get_group_name(SSL_get_group_id(ssl));
  check(SSL_used_hello_retry_request(ssl) == (flight.hellos == 2), "retry");
#else
  const char *group = SSL_get0_group_name(ssl);
#endif
  check(group && (flight.hellos == 1 || flight.hellos == 2), "handshake data");

  // Deliver the request to the same HTTP parser as the Go server. The parent
  // uses synthetic inputs only and never writes headers to the results.
  std::string request;
  while (request.find("\r\n\r\n") == std::string::npos) {
    char buf[4096];
    int n = SSL_read(ssl, buf, sizeof(buf));
    check(n > 0 && request.size() + n <= 16384, "HTTP request");
    request.append(buf, n);
  }
  std::printf("%s %zu %d\n", group, flight.first_bytes, flight.hellos);
  check(std::fwrite(request.data(), 1, request.size(), stdout) == request.size(),
        "request pipe");
  SSL_free(ssl);
  SSL_CTX_free(ctx);
}
