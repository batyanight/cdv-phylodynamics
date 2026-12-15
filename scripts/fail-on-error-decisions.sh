#!/usr/bin/env bash
# Fail loudly when `wildphylo publish check-updates --out-json FILE` recorded
# any decision with level "error" (Entrez or credential failure, or a dataset
# that lost records). check-updates itself exits 0 for those, so without this
# gate they look like "no new records" (home#328).
set -euo pipefail

file="${1:?usage: fail-on-error-decisions.sh DECISIONS.json}"
[ -f "$file" ] || { echo "::error::no decisions file at $file; check-updates wrote nothing" >&2; exit 1; }

errors=$(jq -r '.decisions[]? | select(.level == "error") | "\(.pathogen): \(.reason)"' "$file")
if [ -n "$errors" ]; then
  while IFS= read -r line; do echo "::error::check-updates: $line" >&2; done <<<"$errors"
  exit 1
fi
