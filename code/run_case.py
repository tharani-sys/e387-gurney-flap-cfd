# usage: python run_case.py MESH.msh TAG [iterations]
# Reads the validated 6 deg E387 set-up, swaps in the new mesh, runs, prints CL/CD from the monitor files.
import os, sys, glob, time
os.environ["AWP_ROOT232"] = r"C:\Program Files\ANSYS Inc\v241"   # old PyFluent client -> point at v241
import ansys.fluent.core as pyfluent

MESH = os.path.abspath(sys.argv[1]); TAG = sys.argv[2]
ROT = sys.argv[4] if len(sys.argv) > 4 else None      # test mode: use the case's own mesh, rotated by ROT deg about (0.5, 0)
NITER = int(sys.argv[3]) if len(sys.argv) > 3 else 5000
TEMPLATE = os.environ.get("FLUENT_TEMPLATE", "D:/NACA/Eppler_S387/mesh_C_files/dp0/FFF-2/Fluent/FFF-2.1-6.cas.h5")   # set FLUENT_TEMPLATE to your own Part A case file
RUN = os.path.abspath("run_" + TAG); os.makedirs(RUN, exist_ok=True)
for f in glob.glob(os.path.join(RUN, "*-rfile.out")): os.remove(f)
os.chdir(RUN)

s = pyfluent.launch_fluent(version="2d", precision="double", processor_count=12)
s.tui.file.read_case(TEMPLATE)
if ROT is None:
    s.tui.file.replace_mesh(MESH.replace("\\", "/"))
else:
    try: s.tui.mesh.rotate(ROT, "0.5", "0")
    except Exception as e:
        print("rotate form 1 failed:", e); s.tui.mesh.rotate(ROT + " 0.5 0")
try: s.tui.file.auto_save.data_frequency(0)      # stop writing 1.4 GB of autosave files into the baseline folder
except Exception as e: print("autosave not changed:", e)
s.tui.mesh.check()
s.tui.solve.initialize.initialize_flow()
t0 = time.time()

def series(name):
    fn = glob.glob(os.path.join(RUN, name + "*rfile.out"))
    if not fn: return []
    out = []
    for l in open(fn[0]):
        p = l.split()
        if len(p) >= 2:
            try: out.append(float(p[1]))
            except ValueError: pass
    return out

def stats(v, n=500):
    w = v[-n:]; m = sum(w) / len(w)
    return m, (sum((x - m) ** 2 for x in w) / len(w)) ** 0.5

done = 0; prev = None; conv = False
while done < NITER:
    s.tui.solve.iterate(500); done += 500
    cl, cd = series("lift_coff"), series("drag_coff")
    if cl and cd:
        mcl, scl = stats(cl); mcd, scd = stats(cd)
        print(">>> it %d  min %.1f  CL mean500 %.5f (std %.5f)  CD mean500 %.6f (std %.6f)" % (done, (time.time() - t0) / 60, mcl, scl, mcd, scd), flush=True)
        if prev and done >= 2000 and abs(mcl - prev[0]) / abs(mcl) < 0.003 and abs(mcd - prev[1]) / abs(mcd) < 0.01:
            conv = True; break
        prev = (mcl, mcd)
s.tui.file.write_case_data(TAG + "_final.cas.h5")
s.exit()
cl, cd = series("lift_coff"), series("drag_coff")
mcl, scl = stats(cl); mcd, scd = stats(cd)
print("RESULT %s  iters %d  converged %s  CL %.5f  CD %.6f  (mean of last 500)" % (TAG, done, conv, mcl, mcd))
res = os.path.join(os.path.dirname(RUN), "results.csv")
if not os.path.exists(res): open(res, "w").write("tag,iters,converged,CL,CD,CL_std500,CD_std500,minutes\n")
open(res, "a").write("%s,%d,%s,%.6f,%.7f,%.6f,%.7f,%.1f\n" % (TAG, done, conv, mcl, mcd, scl, scd, (time.time() - t0) / 60))
