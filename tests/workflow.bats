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

# Issue batyanight/home#409: a build whose comparison verdict is "regression"
# must not become the next baseline. It is renamed <date>-regression, which
# wildphylo's dated-build scans (name.isdigit()) skip, and committed under that
# name so the audit trail survives.
QUARANTINE=scripts/quarantine-regression.sh
bats_require_minimum_version 1.5.0  # run --separate-stderr

make_build() {
  mkdir -p "$1/raw"
  [ -z "${2:-}" ] || printf '{"verdict": "%s"}' "$2" > "$1/build_comparison.json"
}

@test "quarantine renames a build whose verdict is regression" {
  b="$BATS_TEST_TMPDIR/builds/cdv/20260201"
  make_build "$b" regression
  run --separate-stderr "$QUARANTINE" "$b"
  [ "$status" -eq 0 ]
  [ "$output" = "$b-regression" ]
  [[ "$stderr" == *"::warning::"* ]]
  [ ! -e "$b" ]
  [ -f "$b-regression/build_comparison.json" ]
}

@test "quarantine leaves review, ok and first builds in place" {
  for v in review ok ""; do
    b="$BATS_TEST_TMPDIR/builds/cdv/2026020${#v}"
    make_build "$b" "$v"
    run --separate-stderr "$QUARANTINE" "$b"
    [ "$status" -eq 0 ]
    [ "$output" = "$b" ]
    [ -d "$b" ]
  done
}

@test "quarantine refuses to overwrite an earlier quarantined build" {
  b="$BATS_TEST_TMPDIR/builds/cdv/20260201"
  make_build "$b" regression
  mkdir -p "$b-regression"
  run "$QUARANTINE" "$b"
  [ "$status" -ne 0 ]
  [ -d "$b" ]
}

@test "commit step stages the quarantined path, not the dated one" {
  block=$(awk '/- name: Commit the audit trail/{f=1} f{print} /git push/{if(f) exit}' "$WF")
  echo "$block" | grep -q 'scripts/quarantine-regression.sh'
  qline=$(echo "$block" | grep -n 'quarantine-regression.sh' | head -1 | cut -d: -f1)
  aline=$(echo "$block" | grep -n 'git add' | head -1 | cut -d: -f1)
  [ "$qline" -lt "$aline" ]
}
