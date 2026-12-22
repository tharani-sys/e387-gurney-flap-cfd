# Small-flap test: 2 mm and 3 mm (0.2% and 0.3% chord) at 6 deg first, then 4 deg. ~8 min per case. Resumable.
import os, subprocess, sys
done = set(l.split(",")[0] for l in open("results.csv")) if os.path.exists("results.csv") else set()
for a in (6, 4):
    for h in (2, 3):
        tag = "flap%02d_a%d" % (h, a)
        if tag in done: continue
        msh = tag + ".msh"
        if os.path.exists(msh): os.remove(msh)
        for nl in (28, 29, 26):
            subprocess.call([sys.executable, "gen_mesh.py", msh, str(h), "e387.csv", str(a)], env=dict(os.environ, NL=str(nl)))
            if os.path.exists(msh):
                open("mesh_log.csv", "a").write("%s,NL=%d\n" % (tag, nl)); break
        else:
            print("MESH FAILED", tag); continue
        subprocess.call([sys.executable, "run_case.py", msh, tag])
print(open("results.csv").read())
