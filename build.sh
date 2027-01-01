#!/bin/sh
set -e
# machin build takes one file, so the generated table is appended to the parser
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cat ff.src pow5.src > "$tmp/ff_all.src"
machin build "$tmp/ff_all.src" -o machin-fastfloat
