#!/usr/bin/env bash
# Build the Gforth runtime needed by the parser, without installing system packages.
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
build=$(mktemp -d)
trap 'rm -rf -- "$build"' EXIT
version=1.0.0
sha256=79c880b68a4a9aa817b7067c21b79acd5b07149fad78f3f630320db410886fa6
archive="$build/gforth.tar.xz"
if [[ $# -eq 1 ]]; then
    cp "$1" "$archive"
else
    curl -fLsS --retry 2 "https://net2o.de/gforth-dist/Snapshots/$version/gforth-$version.tar.xz" -o "$archive"
fi
echo "$sha256  $archive" | sha256sum --check
tar -xJf "$archive" -C "$build"
cd "$build/gforth-$version"
export HOME="$build/home"
mkdir -p "$HOME"
./configure --prefix="$build/local"
make -j4 gforth gforth.fi

mkdir -p "$root/.gforth"
cp gforth gforth.fi mini-oof2.fs struct-val.fs "$root/.gforth/"
"$root/scripts/run_gforth.sh" -e 'warnings off require mini-oof2.fs bye'
