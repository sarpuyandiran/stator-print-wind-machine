# Stator tower winder

STEP file of a stator in, one machine file out. Checked by simulation only; never run on a real machine.

- **Make the machine file:** `node make_job.js stator.step --wire 0.5 --turns 28 --poles 20`. Uses PrusaSlicer, unchanged, as a separate program. Needs Node 18+ and PrusaSlicer (normal or Flatpak). It also simulates the whole wire along the finished needle path (15 to 45 minutes for each phase order, three at most; 64-bit Linux, or gcc on another system) and refuses the job if the needle would meet laid wire or a turn is missing. This is what will run on the machine's own computer.
- **Set up the machine:** all sizes, positions, speeds and temperatures are in `machine.js`. Change them there. The PrusaSlicer profile is made from this file.
- **Try our machine in PrusaSlicer itself:** File > Import > Import Config, then a file from `prusaslicer/`.

| File | What it does |
| --- | --- |
| `core.js` | All calculations: measure the stator, design the tower, slice, plan the wire, check, write G-code |
| `machine.js` | The machine: the only file to change when it is built and measured |
| `make_job.js` | STEP to machine file with PrusaSlicer |
| `wire_test/` | The wire simulation: `wire.c` (compiled with gcc at the first job), `export.js` |
| `step-reader.js`, `earcut.js`, `clipper.js` | Libraries (do not read) |

## The tower
Plain PLA, printed beside the stator. Bottom to top: foot with a clamp block that grips the wire end, cone with three pegs for the phase ends and a few more where a phase turns back or a new phase needs one, one groove for the first wire end, three V grooves for the wires between teeth, core in the shape of the centre hole (0.2 mm gap, adjustable), slit nose that snaps over the stator.
The nose wall gets thicker with the stator height, so snapping on takes about 22 N.
The cone gets narrower upwards, so the wound stator lifts off with its wires.

## Tools the G-code expects
`T0` iron PLA nozzle, `T1` plain PLA nozzle, `T2` needle head (C = turning axis in degrees), `T3` scoop. Everything it calls is in `../machine/klipper/` (`printer.cfg`, `tools.cfg`, `winder.cfg`): `JOB_START BED=60` (homes, levels, measures the bed), `PURGE_NOZZLE S=<temp>` (waste tray and brush), `SCOOP_HOME`, `NEEDLE_AXIS ENABLE=1`, `WIRE_WATCH STATE=1|0`, the tool changes with the locking pins, `SCOOP OPEN=<mm>`, `SCOOP_CHECK` (stops the job if no stator was gripped), `SHUTTLE_HOME` (tool away, X and Y found again), `SCOOP GRIP=<expected mm> FORCE=<N>` (closes until the force is reached, so small print errors do not matter), `WIRE_BRAKE STATE=1|0` (small servo in the needle head that pinches the wire).
Before a run, 12 mm of wire sticks out of the needle. The wire is never cut by the machine.

## The scoop
One fixed part for every stator, 36 to 92 mm across and 10 mm high or more. Three fingers move together like a lathe chuck, so they always centre the stator.
They grip three teeth 120 degrees apart; a three-phase stator always has teeth there. Each finger has a soft pad (top 8 mm of the tooth) and a 4 mm ledge that pushes down on the tooth top. Height does not matter, because only the top edge is touched.
To loosen the print, the scoop pushes along the gripped teeth, never sideways: a tooth is strong lengthwise and weak sideways.
Sizes are in `scoop` in `machine.js`; `scoopFit()` checks each stator.

## Machine layout
Docks are fixed to the frame near the top. Nozzles and scoop go sideways at Z 105, the needle head at Z 155 and on a circle around the wire guide: straight through would hit it. Only the tool in use moves. The wire guide sits right above the tower.
The slicer rounds the first and last 0.5 mm of the stator, because there is no insulation and sharp edges scratch the enamel.

## Which jobs pass the wire simulation
27 December 2026, 26 cases, details in `../study/winding_results.csv`. 14 released, 6 refused because the teeth are too long for the needle arm (11.0 mm fits, 11.5 mm does not), 6 refused because the needle comes too close to laid wire: all three windings of the 36-tooth stator, 18 teeth with 30 and 72 turns, 9 teeth with 96 turns.
- 12-tooth CAD stator, 28 turns: 0.29 mm, also safe with 4 or 6 N pull and with the stator off by 0.2 mm.
- 24-tooth CAD stator, 28 turns, needle 1.5 mm: borderline (0.11 mm; 0.08 mm with the rounded numbers of the machine file; limit 0.10 mm). `make_job.js` will refuse it. A 1.27 mm needle gives more room in the slots but does not solve the wire between the coils. Do not wind it before this is improved.
- Results of the wire program from before 27 December are wrong (copper too thick, contacts missed).
