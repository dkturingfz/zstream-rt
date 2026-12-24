"""Runs `demo` on whole streams and on damaged ones, with few and many threads and small and large pieces.

Usage: check.py DEMO
"""

import random
import subprocess
import sys
import threading
import zlib
from concurrent.futures import ThreadPoolExecutor

SETTINGS = ((1, 4096), (2, 1), (2, 3000), (3, 9000), (4, 1500), (4, 20000), (4, 1 << 20), (7, 6000))


def raw(data, level, strategy, memory):
    c = zlib.compressobj(level, zlib.DEFLATED, -15, memory, strategy)
    return c.compress(data) + c.flush()


def decode(demo, stream, setting):
    done = subprocess.run([demo, *map(str, setting)], input=stream, capture_output=True)
    assert done.returncode in (0, 1), (setting, done.returncode, done.stderr)
    return done.returncode == 0, done.stdout


def decode_slowly(demo, stream, setting, rng):
    """The input comes in small pieces."""
    with subprocess.Popen([demo, *map(str, setting)], bufsize=0, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as p:

        def feed():
            at = 0
            with p.stdin:
                while at < len(stream):
                    at += p.stdin.write(stream[at : at + rng.randint(1, 5000)])

        feeder = threading.Thread(target=feed)
        feeder.start()
        out = p.stdout.read()
        feeder.join()
    return p.returncode == 0, out


def one_block(data):
    """All of the data, below 144, as literals of the fixed code: one block, whatever its size"""
    codes = bytes(int(f"{0x30 + byte:08b}"[::-1], 2) for byte in data)
    return (int.from_bytes(codes, "little") << 3 | 3).to_bytes(len(data) + 2, "little")


def reference(stream):
    d = zlib.decompressobj(-15)
    try:
        out = d.decompress(stream)
    except zlib.error:
        return None
    return out if d.eof else None


def check(demo, name, data, stream):
    rng = random.Random(name)
    assert reference(stream) == data
    for setting in SETTINGS:
        done, out = decode(demo, stream, setting)
        assert done and out == data, f"{name} {setting}: wrong output"

    setting = rng.choice(SETTINGS)
    done, out = decode_slowly(demo, stream, setting, rng)
    assert done and out == data, f"{name} {setting}: wrong output when it comes slowly"

    # What is cut off has no end, and what was written of it is right.
    cut = rng.randrange(len(stream))
    setting = rng.choice(SETTINGS)
    done, out = decode(demo, stream[:cut], setting)
    assert not done and data.startswith(out), f"{name} {setting}: cut at {cut}"

    # A flipped bit must never give a whole output that zlib doesn't give.
    refused = 0
    for _ in range(12):
        broken = bytearray(stream)
        at = rng.randrange(len(broken) * 8)
        broken[at // 8] ^= 1 << at % 8
        setting = rng.choice(SETTINGS)
        done, out = decode(demo, bytes(broken), setting)
        want = reference(bytes(broken))
        assert done == (want is not None) and (not done or out == want), f"{name} {setting}: bit {at}"
        refused += not done
    return len(SETTINGS) + 1, refused


def main():
    demo = sys.argv[1]
    rng = random.Random(1)
    words = [bytes(rng.choices(range(97, 123), k=rng.randint(2, 9))) for _ in range(3000)]
    text = b" ".join(rng.choices(words, k=150000))
    few = bytes(rng.choices(b"abcd", k=600000))
    # What can't be compressed goes into stored blocks.
    noise = rng.randbytes(300000)
    mixed = b"".join(text[i : i + 40000] + noise[i // 4 : i // 4 + 20000] for i in range(0, 800000, 40000))
    samples = (
        ("nothing", b""),
        ("short", b"short"),
        ("text", text),
        ("few", few),
        ("runs", few[:50000] + bytes(200000) + text),
        ("mixed", mixed),
        ("noise", noise),
    )
    kinds = ((1, 0, 9), (6, 0, 8), (9, 0, 1), (6, zlib.Z_FIXED, 8), (6, zlib.Z_HUFFMAN_ONLY, 4))
    # The last is more than the first input holds, so more has to be read before anything is decoded.
    streams = [(f"{name} {kind}", data, raw(data, *kind)) for name, data in samples for kind in kinds]
    streams.append(("one block", text, one_block(text)))
    with ThreadPoolExecutor(2) as pool:
        jobs = [pool.submit(check, demo, *stream) for stream in streams]
        results = [job.result() for job in jobs]
    print(f"{sum(r[0] for r in results)} runs gave the whole output, {sum(r[1] for r in results)} damaged streams were refused")


main()
