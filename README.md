# CFD of the Eppler E387 at low Reynolds number: validation and Gurney flap study

2D RANS study of the Eppler E387 airfoil at chord Reynolds number 500,000 in ANSYS Fluent 2024 R1.
Part A validates the set-up. Part B uses a Python-automated workflow (scripted geometry and mesh, PyFluent runs, Gaussian-process surrogate) to study a Gurney flap.

Full write-up: [`report/E387_CFD_Portfolio_Phase1_Phase2.pdf`](report/E387_CFD_Portfolio_Phase1_Phase2.pdf)

## Part A: baseline and validation
- Three-mesh study (99k, 199k, 400k elements) at 6 deg: medium to fine changed CL by 0.21% and CD by 0.35%. The 199k mesh was used.
- Transition SST (gamma-Re_theta) against NASA TM-4062 wind-tunnel data (Re = 460,000): drag within about 8% at 0, 4, 6 and 10 deg, lift within 2-7%.
- Fully turbulent k-omega SST over-predicted drag by 59-104% at 0-6 deg because it cannot represent the laminar separation bubble.
- Open issue: drag at 8 deg is 17% low with Transition SST.

![k-omega SST vs Transition SST](figures/kw_vs_ts.png)

## Part B: Gurney flap study
- 25 steady runs: 2, 4 and 6 deg; flap heights 2-30 mm (0.2-3% chord); flap thickness fixed at 5 mm (0.5% chord).
- Results are reported only as percentage change from the clean airfoil on the same mesh type.
- Lift rise by 8.5% to 86.9% and drag by 10% to 316%, so **L/D fell in all 22 flapped cases (-1.5% to -55.1%)**. No tested flap improved L/D in this set-up.
- Gaussian-process surrogate (25 runs): leave-one-out mean absolute error CL 1.0%, CD 2.1%, L/D 2.1%.

| Flap height (mm) | 2 | 5 | 10 | 20 | 30 |
|---|---|---|---|---|---|
| Change in L/D at 6 deg | -1.5% | -4.0% | -12.3% | -28.1% | -46.4% |

![Flap results](figures/flap_deltas.png)
![Surrogate](figures/flap_surrogate.png)

## Repository layout
| Path | Content |
|---|---|
| `code/gen_mesh.py` | Builds geometry and mesh with gmsh for a given flap height and angle; writes a Fluent mesh |
| `code/run_case.py` | Runs one case through PyFluent, checks convergence, appends to `results.csv` |
| `code/doe.py`, `code/doe_small.py` | Drivers for the 6/4/2 deg flap runs (resumable) |
| `code/validate.py`, `code/validate2.py` | Clean-airfoil reference runs on the scripted mesh |
| `code/e387.csv` | E387 coordinates (mm) |
| `data/` | Flap results (25 runs), surrogate leave-one-out table, Part A validation data |
| `figures/` | Figures used in the report |
| `report/` | Full report (PDF) |

## How to reproduce
Requires an ANSYS Fluent 2024 R1 licence and your own Fluent case set up as in Part A (not included). Install the packages in `requirements.txt` in a virtual environment, then:

```
cd code
set FLUENT_TEMPLATE=path\to\your_partA_case.cas.h5
python gen_mesh.py case.msh 10 e387.csv 6      # 10 mm flap, 6 deg
python run_case.py case.msh flap10_a6
python doe.py                                  # full matrix
```
`run_case.py` sets `AWP_ROOT232` to the v241 install path, which the old PyFluent 0.13.1 client needs. Adjust the path if Fluent is installed elsewhere.

## Limitations
- Steady solver. Four runs (25 and 30 mm at 4 and 2 deg) were flagged unsteady and need transient runs to confirm their values.
- The clean airfoil on the Part B mesh differs from Part A at 6 deg (CL -2.5%, CD +18%), so only percentage changes are used. No mesh study was made at the flap.
- One flap thickness, sharp corners, 2D, one Reynolds number, free-stream turbulence intensity 0.1%.
- No experimental flap data were used. The surrogate is valid only for 0-30 mm and 2-6 deg and reproduces the CFD, not experiment.
- k-omega SST results come from an earlier mesh than the Transition SST results.

## References
1. R. J. McGhee, B. S. Walker, B. F. Millard, NASA TM-4062, 1988.
2. F. R. Menter, AIAA J. 32(8), 1994.
3. R. B. Langtry, F. R. Menter, AIAA J. 47(12), 2009.
4. M. Drela, XFOIL, 1989. Polars from AirfoilTools.com (Re 500,000, Ncrit 9).
5. R. H. Liebeck, J. Aircraft 15(9), 1978.

Author: Tharanidaran E, Department of Mechanical Engineering, KPR Institute of Engineering and Technology, Coimbatore.
