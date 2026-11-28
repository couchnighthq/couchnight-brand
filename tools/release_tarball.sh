#!/bin/sh
# Build the release assets for a tag: couchnight-brand-dist-<tag>.tar.gz (dist/ as committed at
# the tag; reproducible: git archive + gzip -n) and SHA256SUMS, into the directory given (default out/).
#   tools/release_tarball.sh v0.1.0 [outdir]
set -eu
tag=${1:?usage: tools/release_tarball.sh <tag> [outdir]}
out=${2:-out}
cd "$(dirname "$0")/.."
git rev-parse -q --verify "refs/tags/$tag" >/dev/null || { echo "no tag $tag" >&2; exit 1; }
mkdir -p "$out"
name=couchnight-brand-dist-$tag.tar.gz
git archive --format=tar --prefix="couchnight-brand-$tag/" "$tag" dist | gzip -n -9 > "$out/$name"
( cd "$out" && if command -v sha256sum >/dev/null 2>&1; then sha256sum "$name"; else shasum -a 256 "$name"; fi ) > "$out/SHA256SUMS"
cat "$out/SHA256SUMS"
