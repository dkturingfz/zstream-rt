"""Searches for how each level of //zdeflate should look for matches, by size and speed together.

Usage: levels.py DRIVER TRAIN HELD [SECONDS]

DRIVER is //bench/encode with levels.patch. It keeps the settings that nothing beats in both, and changes them at random, on
the files of the folder TRAIN. Then it prints what they are worth on those of HELD, which the search never sees. Sizes and
times are geometric means over the files, relative to level 6.
"""

import math
import random
import subprocess
import sys
import time
from pathlib import Path

# The bytes that are hashed, where literals are dear and where not, for the first link and for the second or 0. From which
# length on it looks further, how far, and which matches it takes without a plan. Tokens between places where a block may
# end, and whether it tries more codes
LEVELS = {
    6: (3, 4, 0, 0, 8, 0, 8, 1024, 0),
    7: (3, 4, 0, 0, 8, 4, 16, 1024, 0),
    8: (5, 6, 3, 4, 8, 4, 16, 1024, 0),
    9: (4, 6, 3, 4, 4, 8, 32, 512, 1),
    10: (4, 4, 3, 3, 4, 24, 64, 256, 1),
}
CHOICES = (
    (3, 4, 5, 6, 7, 8),
    (3, 4, 5, 6, 7, 8),
    (0, 3, 4, 5),
    (0, 3, 4, 5, 6),
    (4, 5, 6, 7, 8),
    (0, 1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 128, 256),
    (0, 4, 8, 12, 16, 24, 32, 48, 64, 128, 258),
    (128, 192, 256, 384, 512, 768, 1024, 1536, 2048, 4096, 8192),
    (0, 1),
)


def files(folder):
    return sorted(str(path) for path in Path(folder).iterdir())


def run(p, paths, runs=2):
    """The least time and the size for each file"""
    command = [sys.argv[1], *map(str, p), str(runs), *paths]
    lines = subprocess.run(command, check=True, capture_output=True, text=True).stdout.splitlines()
    times, sizes = {}, {}
    for path, taken, size in (line.rsplit(" ", 2) for line in lines):
        times[path] = min(times.get(path, math.inf), int(taken))
        sizes[path] = int(size)
    return sizes, times


def ratio(a, b):
    return math.exp(sum(math.log(a[path] / b[path]) for path in a) / len(a))


def measure(p, paths):
    """Next to a run of level 6 at the same time, since the machine may be faster or slower later"""
    base, own = run(LEVELS[6], paths), run(p, paths)
    return ratio(own[0], base[0]), ratio(own[1], base[1])


def front(seen):
    kept, fastest = [], math.inf
    for p, (_, taken) in sorted(seen.items(), key=lambda item: item[1]):
        if taken < fastest:
            kept.append(p)
            fastest = taken
    return kept


def step(rng, kept):
    p, other = list(rng.choice(kept)), rng.choice(kept)
    if rng.random() < 0.3:
        p = [rng.choice(pair) for pair in zip(p, other)]
    for i in rng.sample(range(len(p)), rng.choice((1, 1, 2, 3))):
        choices = CHOICES[i]
        p[i] = choices[max(0, min(len(choices) - 1, choices.index(p[i]) + rng.choice((-2, -1, 1, 2))))]
    if p[2] == 0:
        p[3:5] = 0, 8
    elif p[3] == 0:
        p[3] = 4
    return tuple(p)


def main():
    train, held = files(sys.argv[2]), files(sys.argv[3])
    seconds = float(sys.argv[4]) if len(sys.argv) > 4 else 60
    rng, until = random.Random(1), time.monotonic() + seconds
    seen = {p: measure(p, train) for p in LEVELS.values()}
    while time.monotonic() < until:
        p = step(rng, front(seen))
        if p not in seen:
            seen[p] = measure(p, train)
            if p in front(seen):
                # It may have been lucky.
                size, taken = measure(p, train)
                seen[p] = size, max(taken, seen[p][1])
    print(f"{len(seen)} tried. Size and time, for the files of the search and for the others:")
    names = {p: level for level, p in LEVELS.items()}
    for p in sorted({*front(seen), *names}, key=lambda p: seen[p][1]):
        print(names.get(p, "-"), p, *(f"{x:.4f}" for x in (*seen[p], *measure(p, held))))


main()
