# Klipper simulation

Runs our three config files and a whole job through the real Klipper program, without a machine. It finds wrong pins, unknown commands, errors in macros and moves outside the travel. It does not know collisions: `rules.py` checks the travel rules, the 3D model checks the rest.

Used on 25 December 2026: Klipper f80637c (30 June 2026) and klipper-toolchanger 94756df (6 April 2026). The `tool_probe_endstop` module of the changer does not work with this Klipper, so we use the normal `[probe]` on T0.

1. Get both programs from GitHub. Build two dictionaries with `make`: STM32H723 (25 MHz crystal, USB on PA11/PA12) and RP2040.
2. Copy the files of the changer's `klipper/extras` into Klipper's `klippy/extras`.
3. Change the paths in `shim.py` and run it. It pretends that the right tool is on the shuttle and writes the path to `trace.txt`.
4. `python3 klippy/klippy.py printer.cfg -i job/machine.gcode -o out.bin -v -d h723.dict -d T0=rp.dict -d T1=rp.dict -d T2=rp.dict -d T3=rp.dict`
5. The program must end with code 0. Then `python3 rules.py trace.txt`.
