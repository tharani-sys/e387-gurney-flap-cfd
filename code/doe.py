# Flap DOE: heights (mm) x AoA, ~28 inflation layers, same set-up as the clean runs. Resumable: skips finished cases.
# Order: 6 deg first, then 4, then 2, so partial results are still usable.  ~10 min per case, 20 runs in total.
# gmsh occasionally fails on one layer count, so 28 -> 29 -> 26 -> 30 is tried and the one used is logged in mesh_log.csv.
import os, subprocess, sys
done = set(l.split(",")[0] for l in open("results.csv")) if os.path.exists("results.csv") else set()
for a in (6, 4, 2):
    for h in (0, 10, 20, 30, 5, 15, 25):
        tag = ("clean_NL28_a%d" % a) if h == 0 else ("flap%02d_a%d" % (h, a))
        if tag in done: continue
        msh = tag + ".msh"
        if os.path.exists(msh): os.remove(msh)
        for nl in (28, 29, 26, 30):
            subprocess.call([sys.executable, "gen_mesh.py", msh, str(h), "e387.csv", str(a)], env=dict(os.environ, NL=str(nl)))
            if os.path.exists(msh):
                open("mesh_log.csv", "a").write("%s,NL=%d\n" % (tag, nl)); break
        else:
            print("MESH FAILED", tag); continue
        subprocess.call([sys.executable, "run_case.py", msh, tag])
print(open("results.csv").read())
