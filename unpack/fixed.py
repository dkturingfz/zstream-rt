"""Tries all that the fixed codes can say on `unpack`: `fixed.py PROGRAM`.

That is each literal, each length, each distance symbol with the least and the most it can stand for, the symbols that
aren't valid, and a stream cut short anywhere. What is expected is checked against Python's zlib first. Each stream is
decoded at once and in small parts, since those take different loops.
"""

import random
import struct
import subprocess
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor

from crafted import DISTANCE_EXTRAS, DISTANCES, FIXED, LENGTH_EXTRAS, LENGTHS, Bits, codes

program = sys.argv[1]
OK, INVALID, SHORT = range(3)
LITERALS, BACKS = codes(FIXED), codes([5] * 32)
PARTS = [[], ["1", "1"], ["7", "9"], ["4096", "300"]]
# A stored block to reach back into
before = random.Random(1).randbytes(32768)
stored = struct.pack("<BHH", 0, len(before), len(before) ^ 0xFFFF) + before


class Stream:
    """A stream of one block with the fixed codes, after the stored one if it is `far`"""

    def __init__(self, far=False):
        self.bits, self.out = Bits(), bytearray(before if far else b"")
        self.first = stored if far else b""
        self.bits.number(0b011, 3)

    def literal(self, byte):
        self.bits.code(LITERALS[byte])
        self.out.append(byte)

    def match(self, length, more, back, further):
        self.bits.code(LITERALS[257 + length])
        self.bits.number(more, LENGTH_EXTRAS[length])
        self.bits.code(BACKS[back])
        self.bits.number(further, DISTANCE_EXTRAS[back])
        for _ in range(LENGTHS[length] + more):
            self.out.append(self.out[-DISTANCES[back] - further])

    def ends(self):
        self.bits.code(LITERALS[256])
        return self.first + self.bits.bytes(), OK, bytes(self.out)


def cases():
    for byte in range(256):
        stream = Stream()
        stream.literal(byte)
        yield stream.ends()
    every = Stream()
    for byte in range(256):
        every.literal(byte)
    yield every.ends()
    for back in range(30):
        for further in {0, (1 << DISTANCE_EXTRAS[back]) - 1}:
            stream = Stream(far=True)
            for length in range(29):
                for more in range(1 << LENGTH_EXTRAS[length]):
                    stream.match(length, more, back, further)
                    stream.literal(length)
            yield stream.ends()
    for symbols in [[LITERALS[286]], [LITERALS[287]], [LITERALS[257], BACKS[30]], [LITERALS[257], BACKS[31]]]:
        # First as the first symbol, and then with much around it
        for around in (0, 400):
            stream = Stream()
            for byte in range(around):
                stream.literal(byte % 256)
            for symbol in symbols:
                stream.bits.code(symbol)
            yield stream.bits.bytes() + bytes(around), INVALID, bytes(stream.out)
    stream = Stream()
    for n in range(60):
        stream.literal(n)
        stream.match(n % 29, 0, n % 10, 0)
    whole, _, out = stream.ends()
    for size in range(len(whole)):
        yield whole[:size], SHORT, None
    yield whole, OK, out


def check(case):
    """How many runs differ"""
    stream, status, out = case
    decoder = zlib.decompressobj(-15)
    try:
        got = decoder.decompress(stream)
        assert status == (OK if decoder.eof else SHORT) and out in (None, got)
        out = got
    except zlib.error:
        assert status == INVALID
    runs = [subprocess.run([program, "raw", *parts], input=stream, capture_output=True) for parts in PARTS]
    return sum((run.returncode, run.stdout) != (status, out) for run in runs)


with ThreadPoolExecutor() as pool:
    different = list(pool.map(check, cases()))
print(f"{len(different)} streams, {sum(map(bool, different))} different")
sys.exit(any(different))
