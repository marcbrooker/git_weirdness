#!/usr/bin/env python3
"""Fuzz git merge-file looking for UNSOUND merges: a clean merge (exit 0, no
conflict markers) whose result is wrong.

Two oracles:
  (A) DUPLICATION: clean merge whose line-multiset contains a line more times
      than it appears in either L or R (content invented / duplicated).
  (B) IDENTICAL-CHANGE MISMERGE: when L == R as whole files, a correct 3-way
      merge MUST return exactly that file. Anything else (conflict OR different
      clean text) is a bug. (We still generate L,R independently; when they
      happen to coincide this oracle fires.)
"""
import itertools, os, random, subprocess, tempfile, collections, sys

ALPHA = "abc"          # small alphabet -> lots of repeats (repeats drive the bug)
random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 0)

def write(d, name, lines):
    p = os.path.join(d, name)
    with open(p, "w") as f:
        f.write("".join(l + "\n" for l in lines))
    return p

def merge(L, O, R, algo):
    with tempfile.TemporaryDirectory() as d:
        pl, po, pr = write(d, "L", L), write(d, "O", O), write(d, "R", R)
        cp = subprocess.run(
            ["git", "merge-file", "--diff-algorithm=" + algo, "-p", pl, po, pr],
            capture_output=True, text=True)
        return cp.returncode, cp.stdout

def rand_file(n):
    return [random.choice(ALPHA) for _ in range(n)]

def mutate(O):
    """Return a new version derived from O by 1-2 INSERTIONS only.
    With insertions only, any explicable merge has length <= |L|+|R|-|O|."""
    L = list(O)
    for _ in range(random.randint(1, 2)):
        L.insert(random.randrange(len(L) + 1), random.choice(ALPHA))
    return L

def has_markers(s):
    return "<<<<<<<" in s or "=======" in s or ">>>>>>>" in s

found = []
TRIALS = 4000
for t in range(TRIALS):
    O = rand_file(random.randint(2, 6))
    L = mutate(O)
    R = mutate(O)
    if L == O or R == O:            # need real changes on both sides
        continue
    for algo in ("histogram", "myers", "minimal", "patience"):
        rc, out = merge(L, O, R, algo)
        clean = (rc == 0 and not has_markers(out))
        res = out.split("\n")[:-1] if out.endswith("\n") else (out.split("\n") if out else [])
        # Oracle B: identical whole-file change must round-trip
        if L == R:
            if not (clean and res == L):
                found.append(("IDENT", algo, O, L, R, rc, out)); 
            continue
        if not clean:
            continue
        # Oracle A: OVER-APPLICATION. Any explicable 3-way merge applies each
        # side's inserted lines at most once, so the sound result can be no
        # longer than |L| + |R| - |O|. A clean merge that exceeds this has
        # invented/duplicated content -> unsound (this is the Fig 4.6 signature).
        if len(res) > len(L) + len(R) - len(O):
            found.append(("OVER", algo, O, L, R, rc, out))
    if found:
        break

if not found:
    print(f"No counterexample in {TRIALS} trials (seed {sys.argv[1] if len(sys.argv)>1 else 0}).")
else:
    kind, algo, O, L, R, rc, out = found[0]
    print(f"COUNTEREXAMPLE [{kind}] algo={algo} exit={rc}")
    print("O =", O)
    print("L =", L)
    print("R =", R)
    print("merged output:")
    print(out)
