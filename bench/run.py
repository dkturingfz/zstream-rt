"""Runs each driver on the same files, in turns: `run.py ROUNDS NAME=PROGRAM... -- FILE...`. Prints median MB/s of output."""

import statistics
import subprocess
import sys

rounds, split = int(sys.argv[1]), sys.argv.index("--")
programs = [argument.split("=", 1) for argument in sys.argv[2:split]]
files = sys.argv[split + 1 :]
times, sizes = {}, {}
for _ in range(rounds):
    for name, program in programs:
        lines = subprocess.run([program, "1", *files], check=True, capture_output=True, text=True).stdout.splitlines()
        for path, time, size in (line.rsplit(" ", 2) for line in lines):
            times.setdefault((path, name), []).append(int(time))
            assert sizes.setdefault(path, size) == size, (path, name)
names = [name for name, _ in programs]
print("| File |", " | ".join(names), "|")
print("| --- |", " | ".join("---:" for _ in names), "|")
for path in files:
    rates = [f"{int(sizes[path]) * 1000 / statistics.median(times[path, name]):.0f}" for name in names]
    print(f"| {path.rsplit('/', 1)[-1]} |", " | ".join(rates), "|")
