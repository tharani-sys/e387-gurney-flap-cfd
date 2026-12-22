"""E387 mesh generator (gmsh) -> Fluent .msh.   usage: python gen_mesh.py OUT.msh [flap_height_mm]
flap_height_mm = 0 (or omitted) -> clean airfoil.  Flap: 5 mm thick, on pressure side at x = 0.995..1.000 m."""
import sys, os, csv, numpy as np, gmsh

OUT = sys.argv[1]
H = float(sys.argv[2]) / 1000.0 if len(sys.argv) > 2 else 0.0   # flap height in m
Y1, GR, NL = 1.2638e-5, 1.15, int(os.environ.get('NL','40'))                                 # first layer, growth, layers (same as baseline)
THK = Y1 * (GR ** NL - 1) / (GR - 1)                             # total inflation thickness
R, XC = 15.0, 0.5                                                # domain radius / centre (chord 1 m)
SZ_AF, SZ_FAR = float(os.environ.get('SZ', '0.004')), 0.5                                       # airfoil edge size, far-field size

# ---- airfoil points (mm -> m) -------------------------------------------------
AOA = np.radians(float(sys.argv[4])) if len(sys.argv) > 4 else 0.0   # AoA made by rotating the airfoil clockwise about (0.5,0); flow stays along +x
def rot(x, y):
    c, s_ = np.cos(AOA), np.sin(AOA)
    return XC + (x - XC) * c + y * s_, -(x - XC) * s_ + y * c
rows = list(csv.reader(open(sys.argv[3] if len(sys.argv) > 3 else 'e387.csv')))[1:]
P = np.array([[float(r[2]), float(r[3])] for r in rows if len(r)>3 and r[2].strip()]) / 1000.0   # starts (1,0) upper surface -> LE -> lower -> back to TE

gmsh.initialize(['-noenv'])
import os; gmsh.option.setNumber('General.Terminal', int(os.environ.get('GT','0')))
g = gmsh.model.geo
pt = lambda x, y, s: g.addPoint(x, y, 0, s)
ptr = lambda x, y, s: g.addPoint(*rot(x, y), 0, s)   # airfoil points (rotated by AoA)

# airfoil: one spline from TE (upper) round the nose to last lower point, then to TE
pids = [ptr(x, y, SZ_AF) for x, y in P]
te = pids[0]
curves_af = []
if H == 0:
    curves_af.append(g.addSpline(pids + [te]))
else:
    # flap: leave lower surface at x=0.995, go down H, along 5 mm, up to TE (1,0)
    # lower surface point nearest x=0.995 is found by clipping the last lower-surface segment
    xs = P[:, 0]
    # P[-1] = (0.99674, 0.00021) is already past x=0.995? -> use points with x<0.995 on lower side
    lo = [i for i in range(len(P)) if i > 30 and xs[i] < 0.995]
    last = lo[-1]
    # point on lower surface at x=0.995 by linear interpolation between P[last] and P[last+1]
    a, b = P[last], P[last + 1]
    t = (0.995 - a[0]) / (b[0] - a[0]); yc = a[1] + t * (b[1] - a[1])
    pc = ptr(0.995, yc, 0.000625)
    pids2 = pids[:last + 1] + [pc]
    curves_af.append(g.addSpline(pids2[:] if False else [pids[0]] + pids[1:last + 1] + [pc]))
    p1 = ptr(0.995, -H, 0.000625); p2 = ptr(1.0, -H, 0.000625)
    curves_af += [g.addLine(pc, p1), g.addLine(p1, p2), g.addLine(p2, te)]

# far field (C-type, same boundary types as the baseline)
pc0 = pt(XC, 0, SZ_FAR); pT = pt(XC, R, SZ_FAR); pB = pt(XC, -R, SZ_FAR); pL = pt(XC - R, 0, SZ_FAR)
pTR = pt(15.0, R, SZ_FAR); pBR = pt(15.0, -R, SZ_FAR)
a1 = g.addCircleArc(pT, pc0, pL); a2 = g.addCircleArc(pL, pc0, pB)
lb = g.addLine(pB, pBR); lo_ = g.addLine(pBR, pTR); lt = g.addLine(pTR, pT)
outer = g.addCurveLoop([a1, a2, lb, lo_, lt])
inner = g.addCurveLoop(curves_af)
s = g.addPlaneSurface([outer, inner])
g.synchronize()
gm = gmsh.model
gm.addPhysicalGroup(1, curves_af, 1, 'airfoil')
gm.addPhysicalGroup(1, [a1, a2, lb, lt], 2, 'inlet')
gm.addPhysicalGroup(1, [lo_], 3, 'outlet')
gm.addPhysicalGroup(2, [s], 4, 'fluid')

# ---- size fields -----------------------------------------------------------------
F = gm.mesh.field
F.add('BoundaryLayer', 1)
F.setNumbers(1, 'CurvesList', curves_af)
F.setNumber(1, 'Size', Y1); F.setNumber(1, 'Ratio', GR); F.setNumber(1, 'Thickness', THK)
F.setNumber(1, 'Quads', 1); F.setNumber(1, 'IntersectMetrics', int(os.environ.get('IM','0')))
F.setNumber(1, 'SizeFar', SZ_AF)
F.setNumbers(1, 'PointsList', [te])
F.setNumbers(1, 'FanPointsList', [te]); F.setNumbers(1, 'FanPointsSizesList', [12])
if not os.environ.get('NOBL'): F.setAsBoundaryLayer(1)

F.add('Distance', 2); F.setNumbers(2, 'CurvesList', curves_af); F.setNumber(2, 'Sampling', 1500)
F.add('Threshold', 3); F.setNumber(3, 'InField', 2)
F.setNumber(3, 'SizeMin', SZ_AF); F.setNumber(3, 'DistMin', THK * 1.2)
F.setNumber(3, 'SizeMax', SZ_FAR); F.setNumber(3, 'DistMax', 9.0)
F.add('Box', 4)
for k, v in dict(VIn=float(os.environ.get('WK', '0.008')), VOut=SZ_FAR, XMin=0.9, XMax=3.0, YMin=-0.3, YMax=0.3, Thickness=0.5).items():
    F.setNumber(4, k, v)
F.add('Ball', 5)
for k, v in dict(Radius=0.03, VIn=0.0015, VOut=SZ_FAR, XCenter=rot(0.005, 0.0)[0], YCenter=rot(0.005, 0.0)[1], Thickness=0.05).items():
    F.setNumber(5, k, v)
F.add('Min', 6); F.setNumbers(6, 'FieldsList', [3, 4, 5])
F.setAsBackgroundMesh(6)

gmsh.option.setNumber('Mesh.MeshSizeExtendFromBoundary', 0)
gmsh.option.setNumber('Mesh.MeshSizeFromPoints', 0)
gmsh.option.setNumber('Mesh.MeshSizeFromCurvature', 0)
gmsh.option.setNumber('Mesh.Algorithm', 6)
gmsh.option.setNumber('Mesh.RecombineAll', int(os.environ.get('RC', '0')))
if os.environ.get('RC'): gmsh.option.setNumber('Mesh.RecombinationAlgorithm', 3); gmsh.option.setNumber('Mesh.Algorithm', 8)
gm.mesh.generate(1)
print('1D nodes',len(gm.mesh.getNodes()[0]))
for tg in (1,2,3,4,5,6): 
    pass
gm.mesh.generate(2)
if os.environ.get('STOP'): print('nodes',len(gm.mesh.getNodes()[0])); sys.exit()

# ---- extract ----------------------------------------------------------------------
tags, xyz, _ = gm.mesh.getNodes()
idx = {int(t): i for i, t in enumerate(tags)}
XY = xyz.reshape(-1, 3)[:, :2]
order = np.argsort(tags); XY = XY[order]                       # node i+1 = tag i+1 (tags are consecutive)
assert int(tags[order][0]) == 1 and int(tags[order][-1]) == len(tags)
cells = []                                                      # list of node-id tuples (1-based), CCW
for et, _, en in zip(*gm.mesh.getElements(2)):
    nn = {2: 3, 3: 4}[int(et)]
    for c in np.array(en, dtype=int).reshape(-1, nn):
        pts = XY[c - 1]
        A = 0.5 * np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
        cells.append(tuple(c) if A > 0 else tuple(c[::-1]))
nq = sum(1 for c in cells if len(c) == 4)
bgroup = {}                                                      # edge key -> zone id
for tag in (1, 2, 3):
    for ents in gm.getEntitiesForPhysicalGroup(1, tag):
        et, _, en = gm.mesh.getElements(1, int(ents))
        for e in np.array(en[0], dtype=int).reshape(-1, 2):
            bgroup[frozenset((int(e[0]), int(e[1])))] = tag
first = {}
interior, bnd = [], {1: [], 2: [], 3: []}
for ci, c in enumerate(cells, 1):
    n = len(c)
    for k in range(n):
        u, v = int(c[k]), int(c[(k + 1) % n]); key = frozenset((u, v))
        if key in first:
            u0, v0, c0 = first.pop(key); interior.append((u0, v0, c0, ci))
        else:
            first[key] = (u, v, ci)
for key, (u, v, c0) in first.items():
    bnd[bgroup[key]].append((u, v, c0, 0))
assert not [k for k in first if k not in bgroup]

# ---- write Fluent .msh (ASCII) -----------------------------------------------------
hx = lambda i: format(i, 'x')
nN, nC = len(XY), len(cells)
nF = len(interior) + sum(len(v) for v in bnd.values())
with open(OUT, 'w') as f:
    f.write('(0 "E387 gmsh->Fluent")\n(2 2)\n')
    f.write(f'(10 (0 1 {hx(nN)} 0 2))\n(12 (0 1 {hx(nC)} 0 0))\n(13 (0 1 {hx(nF)} 0 0))\n')
    f.write(f'(10 (1 1 {hx(nN)} 1 2)(\n')
    for x, y in XY: f.write(f'{x:.12e} {y:.12e}\n')
    f.write('))\n')
    f.write(f'(12 (5 1 {hx(nC)} 1 0)(\n')
    f.write(' '.join('3' if len(c) == 4 else '1' for c in cells) + '\n))\n')
    start = 1
    def wf(zid, bctype, L):
        global start
        if not L: return
        f.write(f'(13 ({hx(zid)} {hx(start)} {hx(start + len(L) - 1)} {hx(bctype)} 2)(\n')
        for u, v, c0, c1 in L: f.write(f'{hx(u)} {hx(v)} {hx(c0)} {hx(c1)}\n')
        f.write('))\n'); start += len(L)
    wf(1, 2, interior)           # interior
    wf(2, 3, bnd[1])             # airfoil wall
    wf(3, 10, bnd[2])            # velocity-inlet
    wf(4, 5, bnd[3])             # pressure-outlet
    f.write('(45 (1 interior interior-surface_body)())\n(45 (2 wall airfoil)())\n(45 (3 velocity-inlet inlet)())\n(45 (4 pressure-outlet outlet)())\n(45 (5 fluid surface_body)())\n')
print(f'nodes {nN}  cells {nC} (quads {nq}, tris {nC-nq})  faces {nF}  airfoil {len(bnd[1])} inlet {len(bnd[2])} outlet {len(bnd[3])}  THK {THK:.4f}')
gmsh.finalize()
