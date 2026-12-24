"""Compares `unpack` with Python's zlib on random streams: `differential.py PROGRAM gzip|zlib|raw SEED SECONDS`.

Half of them are zlib's own, and half are from `crafted.py`. They are whole, cut short, changed, or followed by other
bytes. The buffers have random sizes, and in half of the runs so has the part of them that each call is given. What was
decoded before an error is compared too.
"""

import collections
import ctypes
import os
import random
import struct
import subprocess
import sys
import time
import zlib

from crafted import crafted

program, format, seed, seconds = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
random.seed(seed)
WINDOW = {"gzip": 31, "zlib": 15, "raw": -15}[format]
OK, INVALID, SHORT, MORE, MISMATCH = range(5)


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


def wrapped():
    """A crafted stream in this format, what it decodes to, and whether it is valid"""
    stream, out, valid = crafted()
    if format == "gzip":
        stream = b"\x1f\x8b\x08\0\0\0\0\0\0\xff" + stream + struct.pack("<II", zlib.crc32(out), len(out))
    elif format == "zlib":
        stream = b"\x78\x9c" + stream + struct.pack(">I", zlib.adler32(out))
    return stream, out, valid


class Stream(ctypes.Structure):
    """zlib's `z_stream`"""

    _fields_ = [
        ("next_in", ctypes.c_void_p),
        ("avail_in", ctypes.c_uint),
        ("total_in", ctypes.c_ulong),
        ("next_out", ctypes.c_void_p),
        ("avail_out", ctypes.c_uint),
        ("total_out", ctypes.c_ulong),
        ("message", ctypes.c_char_p),
        ("rest", ctypes.c_void_p * 4),
        ("numbers", ctypes.c_ulong * 3),
    ]


# Python's own module doesn't tell what was decoded before an error.
library = ctypes.CDLL("libz.so.1")
library.zlibVersion.restype = ctypes.c_char_p
room = ctypes.create_string_buffer(1 << 20)


def inflate(data):
    """zlib's last result for one stream, its message, what it wrote, and how many bytes it left"""
    state, out = Stream(), b""
    assert library.inflateInit2_(ctypes.byref(state), WINDOW, library.zlibVersion(), ctypes.sizeof(Stream)) == 0
    source = ctypes.create_string_buffer(data, len(data) + 1)
    state.next_in, state.avail_in = ctypes.addressof(source), len(data)
    while True:
        state.next_out, state.avail_out = ctypes.addressof(room), len(room)
        result = library.inflate(ctypes.byref(state), 0)
        out += ctypes.string_at(room, len(room) - state.avail_out)
        if result != 0 or state.avail_out:
            message = state.message
            library.inflateEnd(ctypes.byref(state))
            return result, message, out, state.avail_in


def expected(stream):
    """The status, the output, and how many bytes zlib left"""
    out = b""
    while True:
        result, message, part, left = inflate(stream)
        out += part
        if result in (0, -5):
            return SHORT, out, left
        if result != 1:
            sums = (b"incorrect data check", b"incorrect length check")
            return (MISMATCH if message in sums else INVALID), out, left
        if format != "gzip":
            return (MORE if left else OK), out, left
        if not left:
            return OK, out, left
        stream = stream[-left:]


counts, different = collections.Counter(), 0
end = time.time() + seconds
while time.time() < end:
    stream, whole, valid = b"", b"", True
    for _ in range(random.choice([1, 1, 3]) if format == "gzip" else 1):
        if random.random() < 0.5:
            data = some_data()
            part, good = packed(data), True
        else:
            part, data, good = wrapped()
        stream, whole, valid = stream + part, whole + data, valid and good
    change = random.random()
    if change < 0.2:
        stream = stream[: random.randrange(len(stream))]
    elif change < 0.5:
        stream = bytearray(stream)
        for _ in range(random.choice([1, 3])):
            most = min(len(stream), random.choice([20, 100, len(stream)]))
            stream[random.randrange(most)] ^= 1 << random.randrange(8)
        stream = bytes(stream)
    elif change < 0.6 and format != "gzip":
        stream += random.randbytes(7)
    status, out, left = expected(stream)
    # So `crafted.py` is right about its own streams.
    assert change < 0.6 or not valid or (status, out) == (OK, whole)
    small = len(stream) + len(out) < 20000
    sizes = [str(random.choice([1, 7, 258, 300, 65536] if small else [300, 65536])) for _ in range(2)]
    if random.random() < 0.5:
        sizes.append(str(random.randrange(1 << 32)))
    run = subprocess.run([program, format, *sizes], input=stream, capture_output=True)
    same = run.stdout == out and (
        run.returncode == status
        # zlib waits for a whole checksum, where `unpack` refuses its first wrong byte.
        or run.returncode in (INVALID, MISMATCH) and status == SHORT and (change >= 0.2 or not valid)
        # `unpack` waits for more bits before it says that no symbol has a code.
        or (run.returncode, status) == (SHORT, INVALID) and left <= 2
    )
    counts[["ok", "invalid", "short", "more", "mismatch"][status]] += 1
    if not same:
        different += 1
        name = f"{format}-{seed}-{different}.bin"
        with open(os.path.join(os.environ.get("TMPDIR", "/tmp"), name), "wb") as file:
            file.write(stream)
        print(f"{name}: buffers {sizes}, exit {run.returncode} for {status}", run.stderr[-200:])
print(format, sum(counts.values()), "streams,", different, "different", dict(counts))
sys.exit(different > 0)
