"""Checks `pack` with Python's zlib on random data: `differential.py PROGRAM SEED SECONDS`.

The buffers have random sizes, and in most of the runs each call is given a random part of them, and some ask for a flush.
The formats are chosen at random. zlib has to give the data back, and after each flush all that was taken until then.
The output has to keep to the bound that the contract gives.
"""

import collections
import random
import subprocess
import sys
import time
import zlib

program, seed, seconds = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
random.seed(seed)
# zlib's name for each format, and the bytes of its header and trailer
FORMATS = {"gzip": (31, 18), "named": (31, 18 + 9), "zlib": (15, 6), "raw": (-15, 0)}


def some_data():
    size = random.choice([0, 1, 2, 3, 50, 3000, 70000, 163840, 300000, 700000])
    size += random.choice([0, 0, random.randint(0, 5000)])
    kind = random.randrange(7)
    if kind == 0:
        return random.randbytes(size)
    if kind == 1:
        return bytes(random.choices(b"abcdefgh \n", k=size))
    if kind == 2:
        parts = [random.randbytes(random.randint(1, 300)) for _ in range(20)]
        return b"".join(random.choices(parts, k=size // 100 + 1))[:size]
    if kind == 3:
        # Parts that don't compress, and matches that reach back into them
        out = bytearray()
        while len(out) < size:
            out += random.randbytes(random.choice([100, 20000, 100000]))
            for _ in range(random.randint(1, 200)):
                at = random.randrange(max(0, len(out) - 32768), len(out))
                out += out[at : at + random.randint(3, 400)]
        return bytes(out)
    if kind == 4:
        # Words with a skewed choice
        words = [bytes(random.choices(b"etaoinshrdlu", k=random.randint(1, 9))) for _ in range(500)]
        return b" ".join(words[min(499, int(random.expovariate(0.02)))] for _ in range(size // 6))
    if kind == 5:
        # A period, with some bytes changed
        period = random.randbytes(random.choice([2, 30, 300, 5000, 32768, 40000]) + random.randint(0, 3))
        out = bytearray((period * (size // len(period) + 1))[:size])
        for _ in range(random.choice([0, 1, 10, 100])):
            if out:
                out[random.randrange(size)] = random.randrange(256)
        return bytes(out)
    return bytes([random.randrange(256)]) * size


runs, flushes, end = collections.Counter(), 0, time.monotonic() + seconds
while time.monotonic() < end:
    data = some_data()
    level = random.choice([1, 1, 6, 7, 8, 9, 10])
    format = random.choice(list(FORMATS))
    bits, around = FORMATS[format]
    command = [program, format, str(level)]
    kind = random.choice(["whole", "parts", "parts", "parts"])
    if kind == "parts":
        # Small buffers take long for much data.
        least = 1 if len(data) < 5000 else 300
        command += [str(random.randint(least, random.choice([1000, 70000, 400000]))) for _ in range(2)]
        command.append(str(random.getrandbits(63)))
    done = subprocess.run(command, input=data, capture_output=True, timeout=60)
    assert done.returncode == 0, (seed, command, done.stderr)
    out, count = done.stdout, 0
    decoder, taken, given = zlib.decompressobj(bits), 0, 0
    for line in done.stderr.splitlines():
        now_taken, now_given = map(int, line.split())
        part = decoder.decompress(out[given:now_given])
        assert part == data[taken:now_taken] and not decoder.eof, (seed, command, count)
        taken, given, count = now_taken, now_given, count + 1
    assert decoder.decompress(out[given:]) == data[taken:], (seed, command)
    if format == "named":
        assert out.startswith(b"\x1f\x8b\x08\x08" + (10**9).to_bytes(4, "little") + b"\0\xffsome.txt\0")
    assert decoder.eof and not decoder.unused_data, (seed, command)
    assert len(out) <= len(data) + 6 * (len(data) // 1024) + 12 * (count + 1) + around, (seed, command, len(out))
    runs[f"{format} {kind}"] += 1
    flushes += count
print(f"{sum(runs.values())} streams, {flushes} flushes: {dict(runs)}")
