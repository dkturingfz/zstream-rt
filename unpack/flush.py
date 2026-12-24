"""Tries whether `unpack` holds output back: `flush.py PROGRAM`.

It sends messages down a pipe, each of them flushed by zlib, and expects each one whole before it sends the next.
The last one ends the stream, and has to come out while the pipe is still open.
"""

import os
import random
import select
import subprocess
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor

program = sys.argv[1]
FORMATS = {"gzip": 31, "zlib": 15, "raw": -15}
PARTS = [[], ["1", "7"], ["4096", "300"]]
MESSAGES = 100


def check(case):
    """How many messages came late or wrong, of the first that did"""
    form, level, flush, parts = case
    rng = random.Random(repr(case))
    packer = zlib.compressobj(level, zlib.DEFLATED, FORMATS[form])
    with subprocess.Popen([program, form, *parts], bufsize=0, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as it:
        for left in reversed(range(MESSAGES)):
            message = bytes(rng.choices(b"abcdef ", k=rng.choice([1, 5, 100, 3000, 20000])))
            if rng.random() < 0.2:
                message = message[:1] * len(message)
            it.stdin.write(packer.compress(message) + packer.flush(flush if left else zlib.Z_FINISH))
            got = b""
            while len(got) < len(message):
                if not select.select([it.stdout], [], [], 10)[0]:
                    break
                got += os.read(it.stdout.fileno(), 65536) or b"it ended"
            if got != message:
                it.kill()
                return 1
        it.stdin.close()
        assert it.stdout.read() == b""
    return int(it.returncode != 0)


cases = [
    (form, level, flush, parts)
    for form in FORMATS
    for level in (0, 1, 6)
    for flush in (zlib.Z_PARTIAL_FLUSH, zlib.Z_SYNC_FLUSH, zlib.Z_FULL_FLUSH)
    for parts in PARTS
]
with ThreadPoolExecutor(os.cpu_count()) as pool:
    late = sum(pool.map(check, cases))
print(f"{len(cases)} streams of {MESSAGES} messages, {late} held back or wrong")
sys.exit(late > 0)
