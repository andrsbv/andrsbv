#!/usr/bin/env bash
# Build both clients from a pinned local checkout. The checkout stays untouched.
set -euo pipefail
if [ "$#" -ne 1 ]; then
    echo "Usage: bash replay.sh /path/to/session-manager-plugin" >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$1" && pwd)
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
go run "$here/probe.go" base patched > results.csv
cat results.csv
if [ -f "$here/$version.csv" ]; then
    diff -u "$here/$version.csv" results.csv >&2
    echo "Matched $version.csv" >&2
fi
