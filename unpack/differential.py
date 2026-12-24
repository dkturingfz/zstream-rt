"""Compares `unpack` with Python's zlib on random streams: `differential.py PROGRAM gzip|zlib|raw SEED SECONDS`.

The streams are whole, cut short, changed, or followed by other bytes. The buffers have random sizes.
"""

import collections
import os
import random
import subprocess
import sys
import time
import zlib

program, format, seed, seconds = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
random.seed(seed)
WINDOW = {"gzip": 31, "zlib": 15, "raw": -15}[format]
OK, INVALID, SHORT, MORE = range(4)


def some_data():
    size = random.choice([0, 1, 50, 3000, 70000, 300000])
    kind = random.randrange(5)
    if kind == 0:
        return random.randbytes(size)
    if kind == 1:
        return bytes(random.choices(b"abcdefgh \n", k=size))
    if kind == 2:
        parts = [random.randbytes(random.randint(1, 300)) for _ in range(20)]
        return b"".join(random.choices(parts, k=size // 100 + 1))[:size]
    if kind == 3:
        # Stored blocks, and matches that reach back into them
        out = bytearray()
        while len(out) < size:
            out += random.randbytes(random.choice([100, 20000, 100000]))
            for _ in range(random.randint(1, 200)):
                at = random.randrange(max(0, len(out) - 32000), len(out))
                out += out[at : at + random.randint(3, 400)]
        return bytes(out)
    return bytes([random.randrange(256)]) * size


def packed(data):
    packer = zlib.compressobj(random.choice([0, 1, 6, 9]), 8, WINDOW, random.choice([1, 8, 9]), random.randrange(5))
    out, at = b"", 0
    while at < len(data):
        size = random.randint(1, 40000)
        out += packer.compress(data[at : at + size])
        at += size
        if random.random() < 0.2:
            out += packer.flush(random.choice([zlib.Z_PARTIAL_FLUSH, zlib.Z_SYNC_FLUSH, zlib.Z_FULL_FLUSH]))
    return out + packer.flush()


def expected(stream):
    out, first = b"", True
    while True:
        unpacker = zlib.decompressobj(WINDOW)
        try:
            out += unpacker.decompress(stream)
        except zlib.error:
            # What zlib had decoded by then isn't known.
            return INVALID, None
        if not unpacker.eof:
            # zlib waits for a whole checksum, where `unpack` refuses its first wrong byte.
            return SHORT, out
        stream = unpacker.unused_data
        if format != "gzip":
            return (MORE if stream else OK), out
        if not stream:
            return OK, out


counts, different = collections.Counter(), 0
end = time.time() + seconds
while time.time() < end:
    stream = b"".join(packed(some_data()) for _ in range(random.choice([1, 1, 3]) if format == "gzip" else 1))
    change = random.random()
    cut = change < 0.2
    if cut:
        stream = stream[: random.randrange(len(stream))]
    elif change < 0.5:
        stream = bytearray(stream)
        for _ in range(random.choice([1, 3])):
            most = min(len(stream), random.choice([20, 100, len(stream)]))
            stream[random.randrange(most)] ^= 1 << random.randrange(8)
        stream = bytes(stream)
    elif change < 0.6 and format != "gzip":
        stream += random.randbytes(7)
    status, out = expected(stream)
    small = len(stream) < 5000
    sizes = [str(random.choice([1, 7, 300, 65536] if small else [300, 65536])) for _ in range(2)]
    run = subprocess.run([program, format, *sizes], input=stream, capture_output=True)
    same = run.returncode == status and (out is None or run.stdout == out)
    # The checksum of a stream that was changed and lacks its end may be wrong already.
    same = same or (not cut and status == SHORT and run.returncode == INVALID and run.stdout == out)
    counts[["ok", "invalid", "short", "more"][status]] += 1
    if not same:
        different += 1
        name = f"{format}-{seed}-{different}.bin"
        with open(os.path.join(os.environ.get("TMPDIR", "/tmp"), name), "wb") as file:
            file.write(stream)
        print(f"{name}: buffers {sizes}, exit {run.returncode} for {status}", run.stderr[-200:])
print(format, sum(counts.values()), "streams,", different, "different", dict(counts))
sys.exit(different > 0)
