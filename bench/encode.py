"""Runs each encoder at each level on the same files, in turns: `encode.py ROUNDS NAME=PROGRAM:LEVELS... -- FILE...`.

LEVELS is like `1,6,9`. Prints for each level the sizes, next to the first program's at its first level, and MB/s of input,
both for all files together, and then the MB/s and the ratio of each file.
"""

import os
import statistics
import subprocess
import sys

rounds, split = int(sys.argv[1]), sys.argv.index("--")
settings = []
for argument in sys.argv[2:split]:
    name, program = argument.split("=", 1)
    program, levels = program.rsplit(":", 1)
    settings += [(name, program, level) for level in levels.split(",")]
files = sys.argv[split + 1 :]
times, sizes = {}, {}
for _ in range(rounds):
    for setting in settings:
        command = [setting[1], setting[2], "1", *files]
        lines = subprocess.run(command, check=True, capture_output=True, text=True).stdout.splitlines()
        for path, time, size in (line.rsplit(" ", 2) for line in lines):
            times.setdefault((setting, path), []).append(int(time))
            assert sizes.setdefault((setting, path), int(size)) == int(size), (path, setting)
speed = {key: statistics.median(value) for key, value in times.items()}
lengths = {path: os.path.getsize(path) for path in files}
print("| Encoder | Level | Size | MB/s |\n| --- | ---: | ---: | ---: |")
for setting in settings:
    size = statistics.mean(sizes[setting, path] / sizes[settings[0], path] for path in files)
    rate = sum(lengths.values()) * 1000 / sum(speed[setting, path] for path in files)
    print(f"| {setting[0]} | {setting[2]} | {size * 100:.1f}% | {rate:.0f} |")
print("\n| File |", " | ".join(f"{name} {level}" for name, _, level in settings), "|")
print("| --- |", " | ".join("---:" for _ in settings), "|")
for path in files:
    cells = [f"{lengths[path] * 1000 / speed[s, path]:.0f}, {sizes[s, path] / lengths[path] * 100:.2f}%" for s in settings]
    print(f"| {os.path.basename(path)} |", " | ".join(cells), "|")
