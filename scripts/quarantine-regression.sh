#!/usr/bin/env bash
# Keep a build that `wildphylo gates compare` judged a regression out of the
# baseline, without losing its audit trail (home#409).
#
# Usage: quarantine-regression.sh BUILD_DIR
#
# Reads BUILD_DIR/build_comparison.json. When its verdict is "regression",
# renames BUILD_DIR to BUILD_DIR-regression. wildphylo picks a baseline from
# the dated build directories only (names that are all digits): `publish
# check-updates` takes the newest one with a raw/<id>.acc, and `gates compare`
# the one before the newest. A name ending in -regression is neither, so the
# next run compares against the last good build and reports the loss again.
# .gitignore's builds/*/*/ patterns still match, so the renamed build commits
# the same files.
#
# Prints the path to stage: the renamed one, or BUILD_DIR unchanged (any other
# verdict, or no comparison JSON, which is what a first build leaves).
set -euo pipefail

build="${1:?usage: quarantine-regression.sh BUILD_DIR}"
build="${build%/}"
json="$build/build_comparison.json"

verdict=""
[ -f "$json" ] && verdict=$(jq -r '.verdict // ""' "$json")

if [ "$verdict" != "regression" ]; then
  printf '%s\n' "$build"
  exit 0
fi

target="$build-regression"
if [ -e "$target" ]; then
  echo "::error::$target already exists; not overwriting an earlier quarantined build" >&2
  exit 1
fi
mv "$build" "$target"
echo "::warning::comparison verdict is regression; committing the build as $target so it is not the next baseline" >&2
printf '%s\n' "$target"
