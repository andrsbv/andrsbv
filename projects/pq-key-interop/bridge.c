/* Link one library per executable. Public fixtures only. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <openssl/crypto.h>
#include <openssl/err.h>
#include <openssl/evp.h>
#include <openssl/sha.h>
#include <openssl/x509.h>

#if defined(EXPECT_AWSLC) != defined(OPENSSL_IS_AWSLC) || \
    defined(EXPECT_BORINGSSL) != defined(OPENSSL_IS_BORINGSSL)
#error "Check the include path for the selected library"
#endif

#define CHECK(expr)                                                                                \
    do {                                                                                           \
        if (!(expr)) {                                                                             \
            fprintf(stderr, "bridge.c:%d: %s failed\n", __LINE__, #expr);                          \
            ERR_print_errors_fp(stderr);                                                           \
            exit(EXIT_FAILURE);                                                                    \
        }                                                                                          \
    } while (0)

static size_t read_input(const char *path, unsigned char *buf, size_t size) {
    FILE *f = path ? fopen(path, "rb") : stdin;
    CHECK(f != NULL);
    size_t n = fread(buf, 1, size, f);
    CHECK(!ferror(f) && n < size);
    if (path)
        CHECK(fclose(f) == 0);
    return n;
}

static void emit(const unsigned char *buf, size_t n) { CHECK(fwrite(buf, 1, n, stdout) == n); }

static EVP_PKEY *load_key(const char *path, int is_public) {
    unsigned char der[8192];
    size_t n = read_input(path, der, sizeof(der));
#ifdef OPENSSL_IS_BORINGSSL
    /* These algorithms require explicit selection in BoringSSL's DER parser. */
    const EVP_PKEY_ALG *algs[] = {EVP_pkey_ml_dsa_65(), EVP_pkey_ml_dsa_87(),
                                  EVP_pkey_ml_kem_768(), EVP_pkey_ml_kem_1024()};
    const size_t count = sizeof(algs) / sizeof(algs[0]);
    EVP_PKEY *key = is_public ? EVP_PKEY_from_subject_public_key_info(der, n, algs, count)
                              : EVP_PKEY_from_private_key_info(der, n, algs, count);
    CHECK(key != NULL);
#else
    const unsigned char *p = der;
    EVP_PKEY *key;
    if (is_public) {
        key = d2i_PUBKEY(NULL, &p, (long)n);
    } else {
        PKCS8_PRIV_KEY_INFO *info = d2i_PKCS8_PRIV_KEY_INFO(NULL, &p, (long)n);
        CHECK(info != NULL);
        key = EVP_PKCS82PKEY(info);
        CHECK(key != NULL);
        PKCS8_PRIV_KEY_INFO_free(info);
    }
    CHECK(key != NULL && p == der + n);
#endif
    return key;
}

static void signature(EVP_PKEY *key, const char *path, int sign) {
    unsigned char message[8192], sig[8192];
    size_t n = read_input(path, message, sizeof(message));
    size_t len = sizeof(sig);
    EVP_MD_CTX *ctx = EVP_MD_CTX_new();
    CHECK(ctx != NULL);
    if (sign) {
        CHECK(EVP_DigestSignInit(ctx, NULL, NULL, NULL, key) == 1);
        CHECK(EVP_DigestSign(ctx, sig, &len, message, n) == 1);
        emit(sig, len);
    } else {
        len = read_input(NULL, sig, sizeof(sig));
        CHECK(EVP_DigestVerifyInit(ctx, NULL, NULL, NULL, key) == 1);
        CHECK(EVP_DigestVerify(ctx, sig, len, message, n) == 1);
    }
    EVP_MD_CTX_free(ctx);
}

static void kem(EVP_PKEY *key, int encapsulate) {
    unsigned char secret[32], digest[SHA256_DIGEST_LENGTH], ct[2048];
    size_t slen = sizeof(secret), clen = sizeof(ct);
    EVP_PKEY_CTX *ctx = EVP_PKEY_CTX_new(key, NULL);
    CHECK(ctx != NULL);
    if (encapsulate) {
#ifndef OPENSSL_IS_AWSLC
        CHECK(EVP_PKEY_encapsulate_init(ctx, NULL) == 1);
#endif
        CHECK(EVP_PKEY_encapsulate(ctx, ct, &clen, secret, &slen) == 1);
    } else {
        clen = read_input(NULL, ct, sizeof(ct));
#ifndef OPENSSL_IS_AWSLC
        CHECK(EVP_PKEY_decapsulate_init(ctx, NULL) == 1);
#endif
        CHECK(EVP_PKEY_decapsulate(ctx, secret, &slen, ct, clen) == 1);
    }
    CHECK(slen == sizeof(secret));
    CHECK(SHA256(secret, slen, digest) != NULL);
    OPENSSL_cleanse(secret, sizeof(secret));
    emit(digest, sizeof(digest));
    if (encapsulate)
        emit(ct, clen);
    EVP_PKEY_CTX_free(ctx);
}

int main(int argc, char **argv) {
    CHECK(argc >= 2);
    const char *op = argv[1];
    if (!strcmp(op, "version")) {
#ifdef OPENSSL_IS_AWSLC
        puts("AWS-LC " AWSLC_VERSION_NUMBER_STRING);
#else
        puts(OpenSSL_version(OPENSSL_VERSION));
#endif
        return 0;
    }
    CHECK(argc == 3 || argc == 4);
    int pub = !strcmp(op, "public") || !strcmp(op, "verify") || !strcmp(op, "encap");
    EVP_PKEY *key = load_key(argv[2], pub);
    if (!strcmp(op, "public") || !strcmp(op, "derive")) {
        unsigned char *der = NULL;
        int n = i2d_PUBKEY(key, &der);
        CHECK(n > 0 && der != NULL);
        emit(der, (size_t)n);
        OPENSSL_free(der);
    } else if (!strcmp(op, "sign") || !strcmp(op, "verify")) {
        CHECK(argc == 4);
        signature(key, argv[3], !pub);
    } else if (!strcmp(op, "encap") || !strcmp(op, "decap")) {
        kem(key, pub);
    } else {
        fprintf(stderr, "Unknown operation\n");
        return 2;
    }
    EVP_PKEY_free(key);
    CHECK(fflush(stdout) == 0);
    return 0;
}
