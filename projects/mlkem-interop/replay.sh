#!/usr/bin/env bash
# Build fresh, pinned checkouts. Only matrix.py writes to standard output.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"

checkout() {
    local repo=$1 dir=$2 rev=$3
    git init -q "$dir"
    git -C "$dir" fetch -q --depth 1 "https://github.com/$repo.git" "$rev"
    git -C "$dir" checkout -q --detach FETCH_HEAD
    test "$(git -C "$dir" rev-parse HEAD)" = "$rev"
}

build_crypto() {
    local dir=$1
    shift
    cmake -S "$dir" -B "build-$dir" -GNinja -DCMAKE_BUILD_TYPE=Release \
        -DBUILD_TESTING=OFF "$@"
    cmake --build "build-$dir" --target crypto --parallel "${JOBS:-4}"
}

build_workers() {
    go version
    pkg-config --atleast-version=3.5 libcrypto
    pkg-config --modversion libcrypto
    checkout cloudflare/circl circl d98d358c61151079c8dfac146564cd4934e7f349
    checkout google/boringssl bssl f24cd3cd5e22fcfda0080cfe2da127db5b26e8d3
    checkout aws/aws-lc aws 39b142ec346e514af5e49cbd6036e2ed3b893466
    build_crypto bssl
    build_crypto aws -DBUILD_LIBSSL=OFF

    local cxx=("${CXX:-c++}" -O2 -std=c++17 -Wall -Wextra -Werror "$here/peer.cc")
    "${cxx[@]}" -DUSE_BORINGSSL -Ibssl/include build-bssl/libcrypto.a -lpthread -ldl -o boringssl
    "${cxx[@]}" -DUSE_AWSLC -Iaws/include build-aws/crypto/libcrypto.a -lpthread -ldl -o awslc
    local flags
    read -r -a flags <<< "$(pkg-config --cflags --libs libcrypto)"
    "${cxx[@]}" "${flags[@]}" -o openssl
    (cd circl && GOWORK=off go build -mod=readonly -trimpath -o "$work/go-peer" "$here/peer.go")
}

build_workers >&2
python3 "$here/matrix.py" "$work" "$@"
