#!/bin/bash
# Runs the ANSYS comparison. Start in a terminal:  bash run_ansys.sh   (set ANSYSLMD_LICENSE_FILE to your licence server first)
# Finished cases are skipped, so it can be stopped (Ctrl+C) and started again.
cd "$(dirname "$0")" || exit 1; mkdir -p results; W=$(mktemp -d "$HOME/ansys_wire_XXXX")
A=$(command -v ansys261 || ls "$HOME"/ansys_inc/v*/ansys/bin/ansys261 2>/dev/null | tail -1)
[ -z "$A" ] && { echo "ANSYS was not found."; exit 1; }
R=$(cd "$(dirname "$A")/../.." && pwd)
run(){ "$A" -b -np 4 -smp -dir "$W" -j "$1" -i "$2" -o "$W/$1.out" > "$W/$1.screen" 2>&1; }
# start test; ANSYS brings some old libraries itself, use them if this system lacks them
printf '/BATCH\n/PREP7\nET,1,MASS21\n*CFOPEN,start,txt\n*VWRITE,1.0\n(F6.1)\n*CFCLOS\nFINISH\n/EXIT,NOSAVE\n' > "$W/start.dat"
echo "Starting ANSYS (test) ..."
for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
  run start "$W/start.dat"; L=$(cat "$W/start.screen" "$W/start.out" 2>/dev/null | sed -n 's/.*loading shared libraries: \([^:]*\):.*/\1/p' | head -1); [ -z "$L" ] && break
  F=$(find "$R" -name "$L" 2>/dev/null | head -1); [ -z "$F" ] && { echo "Library $L is missing."; break; }
  mkdir -p "$W/libs"; cp -L "$F" "$W/libs/"; export LD_LIBRARY_PATH="$W/libs:$LD_LIBRARY_PATH"
done
if [ ! -f "$W/start.txt" ]; then cat "$W/start.screen" "$W/start.out" 2>/dev/null | tail -60 > results/start_problem.txt
  echo "ANSYS did not start. Is the licence server reachable? The reason is in results/start_problem.txt"; exit 1; fi
rm -f results/start_problem.txt; echo "ANSYS works."
for c in pull5 pull3 pull8 nofriction wide near finer; do
  [ -f "results/${c}_end.txt" ] && { echo "$c: already done"; continue; }
  echo "$c: running since $(date +%H:%M) ..."; run "$c" "$PWD/case_$c.dat"
  tail -c 6000 "$W/$c.out" > "results/$c.log" 2>/dev/null; grep -E "\*\*\* ERROR|\*\*\* WARNING" -A3 "$W/$c.out" | head -60 > "results/${c}_messages.txt"; cp "$W/$c.mntr" "results/$c.mntr" 2>/dev/null
  if [ -f "$W/${c}_end.txt" ]; then cp "$W/${c}"_{half,end}.txt results/ 2>/dev/null; echo "$c: finished $(date +%H:%M)"; else echo "$c: no result, see results/$c.log"; fi
  rm -f "$W/$c".{rst,esav,emat,full,db,r0*,l*} 2>/dev/null
done
rm -rf "$W"; echo "All done."
