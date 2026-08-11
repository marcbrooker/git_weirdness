#!/usr/bin/env bash
# Reproduce the git merge soundness results in a throwaway temp directory.
# Requires: git, coreutils. Does not touch your repos.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "git version: $(git --version)"
echo

# ---------------------------------------------------------------------------
echo "=== 1. Minimal UNSOUND merge (real two-branch git merge, default ort) ==="
REPO="$TMP/minrepo"; mkdir -p "$REPO"; cd "$REPO"
git init -q; git config user.email t@t; git config user.name t
cp "$HERE/examples/minimal/base.txt" f.txt; git add f.txt; git commit -qm base
git branch base_tag
git checkout -q -b left;  cp "$HERE/examples/minimal/left.txt"  f.txt; git commit -qam left
git checkout -q base_tag; git checkout -q -b right; cp "$HERE/examples/minimal/right.txt" f.txt; git commit -qam right
git checkout -q left
git merge --no-edit right >/dev/null 2>&1 && rc=0 || rc=$?
echo "  base : $(tr '\n' ' ' < "$HERE/examples/minimal/base.txt")"
echo "  left : $(tr '\n' ' ' < "$HERE/examples/minimal/left.txt")   (+1 line)"
echo "  right: $(tr '\n' ' ' < "$HERE/examples/minimal/right.txt")   (+2 lines)"
echo "  MERGE: $(tr '\n' ' ' < f.txt)  exit=$rc  markers=$(grep -c '<<<<<<<\|=======\|>>>>>>>' f.txt || true)"
echo "  sound bound |L|+|R|-|O| = 5+6-4 = 7  ->  git produced $(grep -c . f.txt) = UNSOUND if > 7"
cd "$HERE"
echo

echo "=== per-algorithm (git merge-file) on the same inputs ==="
for a in histogram myers minimal patience; do
  out="$(git merge-file --diff-algorithm=$a -p \
        "$HERE/examples/minimal/left.txt" \
        "$HERE/examples/minimal/base.txt" \
        "$HERE/examples/minimal/right.txt")" && r=0 || r=$?
  printf '  %-10s exit=%s len=%s  %s\n' "$a" "$r" \
    "$(printf '%s\n' "$out" | grep -c .)" "$(printf '%s' "$out" | tr '\n' ' ')"
done
echo

# ---------------------------------------------------------------------------
echo "=== 2. Paper Figure 3 locality (SPURIOUS conflict, expected exit 1) ==="
git merge-file --diff3 -p \
  "$HERE/examples/locality/A.txt" \
  "$HERE/examples/locality/O.txt" \
  "$HERE/examples/locality/B.txt" && r=0 || r=$?
echo "  exit=$r  (1 = conflict, as the paper predicts even for well-separated edits)"
