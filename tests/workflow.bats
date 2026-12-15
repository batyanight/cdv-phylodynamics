#!/usr/bin/env bats
# Guards on .github/workflows/rebuild.yml. Run from the repo root: bats tests

WF=.github/workflows/rebuild.yml

# Issue batyanight/home#327: publish.previous_build() appends the pathogen id,
# so check-updates needs the parent of the pathogen directory.
@test "check-updates gets --builds-dir builds, not builds/cdv" {
  block=$(awk '/wildphylo publish check-updates/{f=1} f{print} /--github-output/{if(f) exit}' "$WF")
  echo "$block" | grep -q -- '--builds-dir builds[[:space:]\\]*$'
  ! echo "$block" | grep -q -- '--builds-dir builds/cdv'
}

@test "gates compare takes the dated build, not a builds directory" {
  # Since the compare step passes --config and --build-dir (home#331), the
  # pathogen directory is derived from the build, so no --builds-dir builds/cdv.
  block=$(awk '/wildphylo gates compare/{f=1} f{print} /\|\| status=/{if(f) exit}' "$WF")
  echo "$block" | grep -q -- '--build-dir'
  ! echo "$block" | grep -q -- '--builds-dir'
}

# Issue batyanight/home#328: an Entrez or credential failure is a decision with
# level "error". It must fail the check job, not look like "no new records".
GATE=scripts/fail-on-error-decisions.sh

@test "gate fails when a decision has level error" {
  printf '{"proceed": false, "pathogens": [], "decisions": [{"pathogen": "cdv", "reason": "could not reach Entrez: NCBI_EMAIL is not set", "level": "error"}]}' > "$BATS_TEST_TMPDIR/d.json"
  run "$GATE" "$BATS_TEST_TMPDIR/d.json"
  [ "$status" -ne 0 ]
  [[ "$output" == *"cdv"* ]]
  [[ "$output" == *"NCBI_EMAIL"* ]]
}

@test "gate passes when no decision is an error" {
  printf '{"proceed": true, "pathogens": ["cdv"], "decisions": [{"pathogen": "cdv", "reason": "ok", "level": "note"}, {"pathogen": "x", "reason": "big", "level": "warn"}]}' > "$BATS_TEST_TMPDIR/d.json"
  run "$GATE" "$BATS_TEST_TMPDIR/d.json"
  [ "$status" -eq 0 ]
}

@test "gate fails when the decision file is missing" {
  run "$GATE" "$BATS_TEST_TMPDIR/absent.json"
  [ "$status" -ne 0 ]
}

@test "check job writes decisions to JSON and runs the gate after check-updates" {
  grep -q -- '--out-json' "$WF"
  grep -q 'scripts/fail-on-error-decisions.sh' "$WF"
}
