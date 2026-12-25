"""Searches for better heuristics for the encoder that setup.sh makes.

Usage: search.py TOOL TRAIN HELD LEVEL [SECONDS]

It hill-climbs on the files of the folder TRAIN from the example's level 8 or 10, and then says what the result is worth
on those of the folder HELD, which the search never sees. A score is the size against that of zlib's level 6, in percent,
as the geometric mean over the files.
"""

import math
import random
import resource
import subprocess
import sys
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# In the order of the tool's arguments
LEVEL_10 = {
    # Bytes that the hashes take, for long and short matches, where literals are dear and where not
    "long_dear": 4, "long_cheap": 5, "short_dear": 3, "short_cheap": 4,
    # From which length on it looks further, how far, and which matches are taken without a plan
    "long": 4, "depth": 64, "cover": 258,
    # Tokens between places where a block may end, and tokens that may wait, in 1024
    "apart": 256, "waiting": 62,
    # Whether it also tries smoothed counts for the codes
    "thorough": 1,
    # What a block's header and a symbol in it are taken to cost, in bits and in 1/256 bits
    "header": 150, "symbol": 870,
    # How much of the earlier counts is kept, in 1/16
    "keep": 12,
    "unused": 0,
    # The first counts of literals and of matches
    "literals": 8, "matches": 1024,
    # Bounds of the prices, in 1/256 bits
    "least": 256, "most": 3328, "most_length": 3328,
    # Up to which length each shorter one is tried too
    "all": 0,
    # The same as `keep`, for the counts of a rehearsal
    "rehearsal_keep": 12,
    "most_distance": 3328,
    # From how many 1/256 bits on literals are dear
    "dear": 1664,
    "least_distance": 256,
    # How often a part is planned again with the counts of its last plan
    "rehearsals": 0,
}
LEVEL_8 = LEVEL_10 | {"long_dear": 5, "long_cheap": 6, "long": 8, "depth": 4, "cover": 16, "apart": 1024, "thorough": 0}

# Those that don't make it much slower
CHOICES = {
    "apart": (64, 128, 192, 256, 384, 512, 768, 1024, 1536, 2048),
    "waiting": (30, 46, 62, 94, 126, 190, 254),
    "header": (60, 90, 110, 130, 150, 170, 190, 220, 260, 320),
    "symbol": (0, 200, 400, 600, 750, 870, 1000, 1200, 1500),
    "keep": (4, 6, 8, 10, 11, 12, 13, 14, 15),
    "literals": (1, 2, 4, 8, 16, 32),
    "matches": (0, 256, 1024, 3000, 8000),
    "least": (64, 128, 256, 384, 512),
    "most": (2560, 2816, 3072, 3328, 3584, 3840),
    "most_length": (2560, 3072, 3328, 3840, 4400),
    "most_distance": (1500, 2000, 2560, 3328, 3840),
    "least_distance": (0, 64, 128, 256, 384),
    "dear": (1500, 1580, 1664, 1720, 1780, 1840),
}


class Files:
    def __init__(self, tool, folder):
        self.tool = tool
        self.data = [path.read_bytes() for path in sorted(Path(folder).iterdir())]
        self.base = [len(zlib.compress(data, 6, -15)) for data in self.data]

    def one(self, p, data):
        stream = subprocess.run([self.tool, *map(str, p.values())], input=data, stdout=subprocess.PIPE, check=True).stdout
        assert zlib.decompress(stream, -15) == data
        return len(stream)

    def score(self, pool, p):
        sizes = pool.map(lambda data: self.one(p, data), self.data)
        return 100 * math.exp(sum(math.log(n / m) for n, m in zip(sizes, self.base)) / len(self.base)) - 100

    def seconds(self, p):
        """The least of five runs, one after the other"""
        times = []
        for _ in range(5):
            before = resource.getrusage(resource.RUSAGE_CHILDREN)
            for data in self.data:
                self.one(p, data)
            after = resource.getrusage(resource.RUSAGE_CHILDREN)
            times.append(after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime)
        return min(times)


def step(rng, p):
    """`p` with one or two numbers moved a little"""
    q = dict(p)
    for name in rng.sample(list(CHOICES), rng.choice((1, 1, 1, 2))):
        choices = CHOICES[name]
        at = min(range(len(choices)), key=lambda i: abs(choices[i] - q[name]))
        q[name] = choices[max(0, min(len(choices) - 1, at + rng.choice((-2, -1, 1, 2))))]
    return q


def main():
    tool, train, held, level = sys.argv[1:5]
    seconds = float(sys.argv[5]) if len(sys.argv) > 5 else 60
    train, held = Files(tool, train), Files(tool, held)
    start = {"8": LEVEL_8, "10": LEVEL_10}[level]
    rng = random.Random(1)
    with ThreadPoolExecutor(3) as pool:
        first = least = train.score(pool, start)
        best, tried, until = start, 0, time.time() + seconds
        while time.time() < until:
            p = step(rng, best)
            tried += 1
            score = train.score(pool, p)
            if score < least:
                best, least = p, score
        print({name: n for name, n in best.items() if n != start[name]})
        print(f"{tried} tried; train {first:+.2f}% -> {least:+.2f}%")
        print(f"held {held.score(pool, start):+.2f}% -> {held.score(pool, best):+.2f}%")
    print(f"seconds on held {held.seconds(start):.2f} -> {held.seconds(best):.2f}")


main()
