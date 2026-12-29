#!/usr/bin/env bash
# Build both clients from a pinned local checkout. The checkout stays untouched.
set -euo pipefail
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
    echo "Usage: bash replay.sh /path/to/session-manager-plugin [NATIVE_PEERS | --zuul]" >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$1" && pwd)
if [ "$#" = 2 ] && [ "$2" != "--zuul" ]; then
    peers=$(cd "$2" && pwd)
fi
revision=51c5a46755fc4c41e13e7fe30e0cc94008973c24
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export GO111MODULE=auto GOPROXY=off GOENV=off GOTOOLCHAIN=local GOWORK=off
unset GODEBUG GOFLAGS
version=$(go env GOVERSION)
echo "Using $version on $(go env GOOS)/$(go env GOARCH)" >&2
git -C "$src" archive "$revision" makefile src vendor | tar -x -C "$work"
cd "$work"
export GOPATH="$work/build/private:$work/vendor"
for build in base patched; do
    if [ "$build" = patched ]; then
        git apply "$here/hybrid.patch"
    fi
    make --silent copy-src >&2
    mkdir "$build"
    for binary in sessionmanagerplugin ssmcli; do
        go build -ldflags "-s -w" -o "$build/$binary" "src/$binary-main/main.go"
    done
done
if [ "${2:-}" = "--zuul" ]; then
    python3 "$here/zuul/compare.py" "$version"
    exit
fi
go build -o probe "$here/probe.go"
check_results() {
    local recorded=$1
    shift
    ./probe "$@" base patched > results.csv
    if [ -f "$here/$recorded" ]; then
        diff -u "$here/$recorded" results.csv >&2
        echo "Matched $recorded" >&2
    else
        echo "No reference for $recorded" >&2
        cat results.csv >&2
    fi
}
check_results "$version.csv"
cat results.csv
if [ "$#" = 2 ]; then
    for stack in openssl boringssl; do
        check_results "native/$stack-$version.csv" -native "$peers/$stack"
    done
fi
