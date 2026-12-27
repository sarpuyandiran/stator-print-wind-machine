# Multi-tool machine for 3D printing and needle winding of motor stators

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25686928.svg)](https://doi.org/10.5281/zenodo.25686928)

Models, code and simulation data of a machine concept. One machine prints a stator core in iron-filled PLA, prints a holder made for that stator, lifts the stator onto the holder and winds it with a needle.

**Status: concept and simulation. The machine has not been built, and no wire has been wound.** Dimensions, speeds and temperatures are design values. Have a qualified person check the design, above all the mains wiring and the safety circuit, before anything is built or used.

## Contents

| Folder | Content |
| --- | --- |
| `planner/` | STEP file of a stator to one machine file: measures the stator, designs its holder, plans the needle path, writes and checks the G-code. All machine sizes are in `machine.js` |
| `planner/wire_test/` | Elastic-plastic model of the wire during winding (`wire.c`) and the export of its input |
| `validation/` | Wire model against closed-form solutions and against Ansys: inputs, results, scripts |
| `study/` | 26 stators and windings: plan, all 116 wire simulations, tables and figures |
| `study/first_path/` | Planner before the corrections (first needle path) |
| `study/job_12_teeth/`, `study/job_24_teeth/` | Complete jobs of the two CAD stators: reports of the checks and simulated wire |
| `machine/` | Metal parts (STEP, DXF, drawings), electrical plan, Klipper configuration, setting gauges |

The 24-tooth stator is an open-source design by another author and is not included: [BLDC V2, Onshape](https://cad.onshape.com/documents/7cd11f35f8e8f5a6c2e480d1/w/39d56be2a0ee05ff0ae22e8b/e/9314d041ae17799876563582).

## Main results

- 14 of 26 windings passed all checks. Six have teeth that are too long for the needle arm. In six the needle comes closer than 0.1 mm to laid wire.
- With the first needle path, a purely geometric check accepted 20 windings; the wire simulation rejected all of them.
- 12-tooth CAD stator, 28 turns: 0.29 mm between needle and laid wire; passed in 6 of 7 variations of pull, friction and position.
- 24-tooth CAD stator, 28 turns: borderline, 0.11 mm (0.08 mm with the rounded coordinates of the machine file); passed in 3 of 7 variations. `make_job.js` refuses it.

## Wire model

- Half a turn around a tooth, seven comparisons with Ansys: largest distance between the wire centre lines 0.07 mm at 0.25 mm point spacing.
- Angle after complete release: 10 and 13 % too small at 0.25 mm spacing, 7 to 8 % at 0.125 mm.
- Assumed: friction 0.2, yield stress 120 MPa, hardening modulus 800 MPa, constant pull, no twist.
- Not compared with a real wire.

## Use

Needs Node 18 or newer, gcc, Python 3 with NumPy and SciPy, and PrusaSlicer for a complete job.

```
# complete job; the wire simulation takes 15 to 45 minutes
node planner/make_job.js study/stator_12_teeth.step --turns 28 --poles 14 --out job

# wire simulation of one generated stator
node study/cases.js out                                   # plans the 24 designs, about 10 minutes
gcc -O3 -march=native -ffast-math -DDS=0.25 planner/wire_test/wire.c -lm -o wire
./wire out/G2A 5 0.2                                      # wire pull 5 N, friction 0.2

# comparison with the stored Ansys results
cd validation && python3 cmp_ansys.py pull3 pull5
```

`validation/ansys/run_ansys.sh` repeats the Ansys calculations and needs a licence. The scripts in `study/figures/` and `study/results_figures.py` document how the figures were made; they need pictures and wire shapes that are not all included.

## Licence

Code: MIT (`LICENSE`). Models, drawings, data and results: CC BY 4.0 (`LICENSE-DATA`). Libraries by others keep their own licences, see `THIRD_PARTY.md`.
