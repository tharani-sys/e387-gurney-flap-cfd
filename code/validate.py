# Clean-E387 validation of the scripted mesh: 2 boundary-layer settings x 2 angles. Leave it running (~40 min).
import os, subprocess, sys
cases = [(28, 0), (28, 6), (40, 0), (40, 6)]          # (inflation layers, AoA deg)
for nl, a in cases:
    tag = "clean_NL%d_a%d" % (nl, a)
    env = dict(os.environ, NL=str(nl))
    subprocess.call([sys.executable, "gen_mesh.py", tag + ".msh", "0", "e387.csv", str(a)], env=env)
    subprocess.call([sys.executable, "run_case.py", tag + ".msh", tag])
print(open("results.csv").read())
