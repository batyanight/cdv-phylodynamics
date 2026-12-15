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

@test "gates compare still gets the pathogen directory builds/cdv" {
  grep -q -- '--builds-dir builds/cdv' "$WF"
}
