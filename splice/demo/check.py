"""Runs `demo` on streams with a block boundary at a place that is known to a byte, and on damaged ones.

Usage: check.py DEMO
"""

import random
import subprocess
import sys
import zlib


def raw(data, level, strategy, cut):
    """The stream, and the byte in which a block ends after `cut` bytes of output."""
    c = zlib.compressobj(level, zlib.DEFLATED, -15, 9, strategy)
    head = c.compress(data[:cut]) + c.flush(zlib.Z_PARTIAL_FLUSH)
    return head + c.compress(data[cut:]) + c.flush(), len(head)


def decode(demo, stream, guess):
    done = subprocess.run([demo, str(guess)], input=stream, capture_output=True)
    assert done.returncode in (0, 1), (done.returncode, done.stderr)
    return done.stdout if done.returncode == 0 else None


def reference(stream):
    d = zlib.decompressobj(-15)
    try:
        out = d.decompress(stream)
    except zlib.error:
        return None
    return out if d.eof else None


def main():
    demo = sys.argv[1]
    rng = random.Random(1)
    words = [bytes(rng.choices(range(97, 123), k=rng.randint(2, 9))) for _ in range(3000)]
    text = b" ".join(rng.choices(words, k=60000))
    few = bytes(rng.choices(b"ACGT", k=300000))
    answers = refused = 0
    # What can't be compressed goes into stored blocks.
    noise = rng.randbytes(150000)
    mixed = b"".join(text[i : i + 40000] + noise[i // 2 : i // 2 + 20000] for i in range(0, 300000, 40000))
    samples = (
        ("text", text),
        ("few", few),
        ("runs", few[:50000] + bytes(200000) + text),
        ("mixed", mixed),
        ("noise", noise),
    )
    for name, data in samples:
        for level, strategy in ((1, 0), (6, 0), (9, 0), (6, zlib.Z_FIXED), (6, zlib.Z_HUFFMAN_ONLY)):
            stream, end = raw(data, level, strategy, len(data) // 2)
            assert reference(stream) == data
            guesses = range(end * 8 - 16, end * 8 + 2)
            found = [decode(demo, stream, g) for g in guesses]
            right = [out for out in found if out is not None]
            assert right, f"{name} {level} {strategy}: no guess was taken"
            assert all(out == data for out in right), f"{name} {level} {strategy}: wrong output"
            answers += len(right)
            refused += len(found) - len(right)

            # A flipped bit must never give what zlib doesn't.
            good = guesses[[out is not None for out in found].index(True)]
            for _ in range(20):
                broken = bytearray(stream)
                at = rng.randrange(len(broken) * 8)
                broken[at // 8] ^= 1 << at % 8
                out = decode(demo, bytes(broken), good)
                assert out is None or out == reference(bytes(broken)), f"{name}: bit {at}"
    print(f"{answers} right guesses gave the whole output, {refused} wrong ones nothing")


main()
