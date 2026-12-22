# Mesh-refinement test on clean E387 at 6 deg (CD was +16% vs baseline). ~40 min.
import os, subprocess, sys
cases = [("quad_fine", dict(SZ="0.002", WK="0.004", RC="1")), ("tri_fine", dict(SZ="0.002", WK="0.004"))]
for tag, v in cases:
    tag = "clean_" + tag + "_a6"
    env = dict(os.environ, NL="40", **v)
    subprocess.call([sys.executable, "gen_mesh.py", tag + ".msh", "0", "e387.csv", "6"], env=env)
    subprocess.call([sys.executable, "run_case.py", tag + ".msh", tag])
print(open("results.csv").read())
