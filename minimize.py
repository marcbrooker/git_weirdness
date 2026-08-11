#!/usr/bin/env python3
"""Find the minimal unsound git merge, ordered by (total inserted lines, |O|).

Insertions-only => sound merged length <= |L|+|R|-|O|. A clean merge (exit 0,
no markers) exceeding it invented content. histogram = what real ort merge uses."""
import os, subprocess, itertools, tempfile
_D = tempfile.mkdtemp()
_PL, _PO, _PR = (os.path.join(_D, n) for n in ("L","O","R"))

def merge(L, O, R):
    for p, xs in ((_PL,L),(_PO,O),(_PR,R)):
        open(p,"w").write("".join(c+"\n" for c in xs))
    cp = subprocess.run(["git","merge-file","--diff-algorithm=histogram","-p",_PL,_PO,_PR],
                        capture_output=True, text=True)
    out=cp.stdout
    res=out.split("\n")[:-1] if out.endswith("\n") else (out.split("\n") if out else [])
    clean=cp.returncode==0 and not any(m in out for m in ("<<<<<<<","=======",">>>>>>>"))
    return clean,res

def vers_exact(O,k):
    seen={tuple(O)}; frontier=[tuple(O)]
    for _ in range(k):
        nxt=set()
        for v in frontier:
            for i in range(len(v)+1):
                for c in "ab":
                    nxt.add(v[:i]+(c,)+v[i:])
        frontier=list(nxt); seen|=nxt
    return [list(v) for v in frontier]  # exactly-k-insert versions

def go():
    for total in (3,4):
        for iL in range(1,total):
            iR=total-iL
            if iL>iR: continue                      # symmetric; swap covers it
            for nO in range(2,6):
                for Ob in itertools.product("ab",repeat=nO):
                    O=list(Ob)
                    Ls=vers_exact(O,iL); Rs=vers_exact(O,iR)
                    for L in Ls:
                        for R in Rs:
                            bound=len(L)+len(R)-len(O)
                            clean,res=merge(L,O,R)
                            if clean and len(res)>bound:
                                return (total,iL,iR,O,L,R,res,bound)
            print(f"  (no hit) total_inserts={total} split={iL}+{iR}", flush=True)
    return None

hit=go()
if hit:
    total,iL,iR,O,L,R,res,bound=hit
    print(f"\nMINIMAL UNSOUND MERGE  (total inserted lines={total}: L+{iL}, R+{iR}):")
    print("  O =",O)
    print("  L =",L)
    print("  R =",R)
    print("  merged =",res,f"(len {len(res)} > sound bound {bound})")
else:
    print("none")
