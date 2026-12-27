# Study on 26 stators

Written before any wire run (26 December 2026). Nothing may be left out afterwards: refused and failed cases are results.

- 8 made-up stators, 50 to 88 mm across, 9 to 36 teeth, each with 3 windings = 24 cases. The two CAD stators (24 and 12 teeth) are added = 26.
- Winding A: 0.5 mm wire, 25 % of the turns that fit, pole number with the highest winding factor.
- Winding B: 0.5 mm wire, 50 %, pole number with the second highest winding factor.
- Winding C: 0.4 mm wire, 75 %, pole number with the highest winding factor.
- The turns that fit are counted by the planner itself for the needle used (1.5 mm for 0.5 mm wire, 1.2 mm for 0.4 mm wire).
- Pull 5 N, friction 0.2, same wire material and same point spacing for all cases.
- Three gates, the same as in `make_job.js`: 1 the planner accepts, 2 needle clearance along the path (iron 0.15, tower 0.3, planned coil 0.15, holder 1 mm), 3 the wire simulation (gaps at least 0.1 mm, turns within 0.8).

`node cases.js <folder>` writes the list `cases.json` and one input folder per accepted case.

Added during the work, 27 December 2026: when a program fails gate 3, the next of the ranked phase orders is tried, three at most. The needle path was improved on these same stators, so the share that passes says nothing about other stators.

## Files
- `cases.js`, `cases.json`: the 24 generated cases, planned with the final planner (`first_path/cases.json`: with the first one). G1 to G8: stators, A to C: windings.
- `winding_results.csv`: all 116 wire runs with the corrected program. `run`: name; `v1_...` first path; `_o1`, `_o2` second and third phase order; `_T4 _T6 _V20 _F10 _F35` pull and friction; `_X2` stator off by 0.2 mm; `_R5` turned by 0.5 degrees; `_s18 _s35 _s50` point spacing; `n7` 24-tooth stator with 1.27 mm needle; `final_...` path read back from the finished machine file; c7 and cB: 24- and 12-tooth CAD stators.
- `wire_logs.tar.gz`: report, setup and call of every run. `results_figures.py`: code of the table and of Figures 4 and 5.
- The runs used a holder foot 1 mm thicker than the final one (2.4 instead of 1.4 mm); everything above the foot is the same, only 1 mm lower. The `final_...`, `_o1/_o2` runs of c7, G1C, G2C, G4B, G5B, G5C, G8 and `n7` used the final holder.
