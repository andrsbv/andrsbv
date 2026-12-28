#!/usr/bin/env bash
# Compile the same loopback peer against each TLS library.
set -euo pipefail
if [ "$#" -ne 2 ]; then
    echo "Usage: bash native/build.sh BORINGSSL_CHECKOUT OUTPUT_DIRECTORY" >&2
    exit 2
fi
src=$(cd "$1" && pwd)
out=$2
here=$(cd "$(dirname "$0")" && pwd)
revision=f24cd3cd5e22fcfda0080cfe2da127db5b26e8d3
if [ "$(git -C "$src" rev-parse HEAD)" != "$revision" ] ||
    ! git -C "$src" diff --quiet HEAD --; then
    echo "Expected a clean BoringSSL checkout at $revision" >&2
    exit 1
fi
mkdir -p "$out"
build="$out/bssl-build"
cmake -S "$src" -B "$build" -GNinja -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF
cmake --build "$build" --target ssl --parallel 4
flags=(-std=c++17 -O2 -Wall -Wextra -Werror)
"${CXX:-c++}" "${flags[@]}" "$here/peer.cc" -lssl -lcrypto -o "$out/openssl"
"${CXX:-c++}" "${flags[@]}" -DEXPECT_BORINGSSL -I"$src/include" "$here/peer.cc" \
    "$build/libssl.a" "$build/libcrypto.a" -lpthread -o "$out/boringssl"
"$out/openssl" --version
echo "BoringSSL $revision"
