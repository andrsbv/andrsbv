// Local test worker. Link each library into a separate executable.
#include <openssl/crypto.h>
#include <openssl/sha.h>
#if defined(USE_BORINGSSL)
#include <openssl/bytestring.h>
#include <openssl/mlkem.h>
#else
#include <openssl/evp.h>
#endif

#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string_view>
#include <type_traits>

namespace {
void check(bool ok, const char *what) {
  if (!ok) {
    std::fprintf(stderr, "%s failed\n", what);
    std::exit(1);
  }
}

template <size_t N>
void read_all(std::array<uint8_t, N> &buffer) {
  check(std::fread(buffer.data(), 1, N, stdin) == N, "read");
}

template <size_t N>
void send(const std::array<uint8_t, N> &buffer) {
  check(std::fwrite(buffer.data(), 1, N, stdout) == N, "write");
}

using Secret = std::array<uint8_t, 32>;

template <int Level>
struct Peer {
  using Public = std::array<uint8_t, Level == 768 ? 1184 : 1568>;
  using Ciphertext = std::array<uint8_t, Level == 768 ? 1088 : 1568>;

#if defined(USE_BORINGSSL)
  static_assert(Secret{}.size() == MLKEM_SHARED_SECRET_BYTES);
  static_assert(Public{}.size() == (Level == 768 ? MLKEM768_PUBLIC_KEY_BYTES
                                                 : MLKEM1024_PUBLIC_KEY_BYTES));
  static_assert(Ciphertext{}.size() == (Level == 768 ? MLKEM768_CIPHERTEXT_BYTES
                                                     : MLKEM1024_CIPHERTEXT_BYTES));
  std::conditional_t<Level == 768, MLKEM768_private_key, MLKEM1024_private_key> sk;

  void generate(Public &pk) {
    if constexpr (Level == 768) {
      MLKEM768_generate_key(pk.data(), nullptr, &sk);
    } else {
      MLKEM1024_generate_key(pk.data(), nullptr, &sk);
    }
  }

  void encapsulate(const Public &encoded, Ciphertext &ct, Secret &ss) {
    CBS bytes;
    CBS_init(&bytes, encoded.data(), encoded.size());
    if constexpr (Level == 768) {
      MLKEM768_public_key pk;
      check(MLKEM768_parse_public_key(&pk, &bytes) == 1, "parse");
      MLKEM768_encap(ct.data(), ss.data(), &pk);
    } else {
      MLKEM1024_public_key pk;
      check(MLKEM1024_parse_public_key(&pk, &bytes) == 1, "parse");
      MLKEM1024_encap(ct.data(), ss.data(), &pk);
    }
    check(CBS_len(&bytes) == 0, "public key length");
  }

  void decapsulate(const Ciphertext &ct, Secret &ss) {
    if constexpr (Level == 768) {
      check(MLKEM768_decap(ss.data(), ct.data(), ct.size(), &sk) == 1, "decap");
    } else {
      check(MLKEM1024_decap(ss.data(), ct.data(), ct.size(), &sk) == 1, "decap");
    }
  }
#else
  using Key = std::unique_ptr<EVP_PKEY, decltype(&EVP_PKEY_free)>;
  using Context = std::unique_ptr<EVP_PKEY_CTX, decltype(&EVP_PKEY_CTX_free)>;
  Key sk{nullptr, EVP_PKEY_free};
#if defined(USE_AWSLC)
  static constexpr int nid = Level == 768 ? NID_MLKEM768 : NID_MLKEM1024;
#else
  static constexpr auto name = Level == 768 ? "ML-KEM-768" : "ML-KEM-1024";
#endif

  void generate(Public &pk) {
#if defined(USE_AWSLC)
    Context ctx(EVP_PKEY_CTX_new_id(EVP_PKEY_KEM, nullptr), EVP_PKEY_CTX_free);
    check(ctx && EVP_PKEY_CTX_kem_set_params(ctx.get(), nid) == 1, "set params");
#else
    Context ctx(EVP_PKEY_CTX_new_from_name(nullptr, name, nullptr), EVP_PKEY_CTX_free);
#endif
    check(ctx && EVP_PKEY_keygen_init(ctx.get()) == 1, "keygen init");
    EVP_PKEY *raw = nullptr;
    check(EVP_PKEY_keygen(ctx.get(), &raw) == 1, "keygen");
    sk.reset(raw);
    size_t n = pk.size();
    check(EVP_PKEY_get_raw_public_key(sk.get(), pk.data(), &n) == 1 &&
              n == pk.size(), "public key export");
  }

  void encapsulate(const Public &encoded, Ciphertext &ct, Secret &ss) {
#if defined(USE_AWSLC)
    Key pk(EVP_PKEY_kem_new_raw_public_key(nid, encoded.data(), encoded.size()),
           EVP_PKEY_free);
#else
    Key pk(EVP_PKEY_new_raw_public_key_ex(nullptr, name, nullptr, encoded.data(),
                                          encoded.size()), EVP_PKEY_free);
#endif
    check(pk != nullptr, "public key import");
    Context ctx(EVP_PKEY_CTX_new(pk.get(), nullptr), EVP_PKEY_CTX_free);
    check(ctx != nullptr, "encap context");
#if !defined(USE_AWSLC)
    check(EVP_PKEY_encapsulate_init(ctx.get(), nullptr) == 1, "encap init");
#endif
    size_t n = ct.size(), m = ss.size();
    check(EVP_PKEY_encapsulate(ctx.get(), ct.data(), &n, ss.data(), &m) == 1 &&
              n == ct.size() && m == ss.size(), "encap");
  }

  void decapsulate(const Ciphertext &ct, Secret &ss) {
    Context ctx(EVP_PKEY_CTX_new(sk.get(), nullptr), EVP_PKEY_CTX_free);
    check(ctx != nullptr, "decap context");
#if !defined(USE_AWSLC)
    check(EVP_PKEY_decapsulate_init(ctx.get(), nullptr) == 1, "decap init");
#endif
    size_t n = ss.size();
    check(EVP_PKEY_decapsulate(ctx.get(), ss.data(), &n, ct.data(), ct.size()) == 1 &&
              n == ss.size(), "decap");
  }
#endif
};

template <int Level>
void run() {
  Peer<Level> peer;
  bool generated = false;
  int op;
  while ((op = std::getchar()) != EOF) {
    typename Peer<Level>::Public pk;
    typename Peer<Level>::Ciphertext ct;
    if (op == 'G') {
      peer.generate(pk);
      generated = true;
      send(pk);
    } else {
      Secret ss;
      if (op == 'E') {
        read_all(pk);
        peer.encapsulate(pk, ct, ss);
        send(ct);
      } else {
        check(op == 'D' && generated, "command");
        read_all(ct);
        peer.decapsulate(ct, ss);
      }
      std::array<uint8_t, SHA256_DIGEST_LENGTH> digest;
      check(SHA256(ss.data(), ss.size(), digest.data()) != nullptr, "confirmation");
      OPENSSL_cleanse(ss.data(), ss.size());
      send(digest);
    }
    check(std::fflush(stdout) == 0, "flush");
  }
  check(!std::ferror(stdin), "input");
}
}  // namespace

int main(int argc, char **argv) {
  if (argc != 2) return 2;
  const std::string_view level(argv[1]);
  if (level == "768") run<768>();
  else if (level == "1024") run<1024>();
  else return 2;
}
