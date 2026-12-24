"""Compares `zcat` with Python's gzip: `check.py PROGRAM`.

`unpack/differential.py` tries the decoder itself. This is about the loop: files longer than its buffers, reads that give
only a few bytes, files that end too early or are damaged, and an output that fails.
"""

import gzip
import os
import random
import subprocess
import sys
import threading

program = sys.argv[1]
rng = random.Random(1)
long = b"".join(b"%d %x\n" % (i, i * i) for i in range(30000)) + rng.randbytes(200000)
several = b"".join(gzip.compress(part, level) for level, part in [(9, b"a" * 300000), (0, long), (1, b""), (6, b"end")])
decoded = b"a" * 300000 + long + b"end"


def run(file, small=False):
    """Its status and output. With `small`, it gets the file in small pieces."""

    def give():
        try:
            for start in range(0, len(file), size):
                it.stdin.write(file[start : start + size])
            it.stdin.close()
        except BrokenPipeError:
            pass  # It has refused the file.

    size = 777 if small else 1 << 20
    with subprocess.Popen([program], bufsize=0, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as it:
        giver = threading.Thread(target=give)
        giver.start()
        out = it.stdout.read()
        giver.join()
    return it.returncode, out


assert gzip.decompress(several) == decoded
for file, out in [(gzip.compress(b""), b""), (gzip.compress(b"x"), b"x"), (several, decoded)]:
    for small in [False, True]:
        assert run(file, small) == (0, out)

tried = 0
for file, out in [(several, decoded), (gzip.compress(b"hello"), b"hello")]:
    cuts = [0, 1, 9, 10, len(file) - 8, len(file) - 1] + [rng.randrange(len(file)) for _ in range(30)]
    for cut in cuts:
        status, start = run(file[:cut])
        assert status == 2 and out.startswith(start), cut
        tried += 1
    # A wrong checksum, and bytes before and after
    for bad in [file[:-8] + bytes([file[-8] ^ 1]) + file[-7:], file + b"\0", b"\0" + file]:
        status, start = run(bad)
        assert status == 2 and out.startswith(start)
        tried += 1

with open("/dev/full", "wb") as full:
    assert subprocess.run([program], input=several, stdout=full).returncode == 1
folder = os.open("/", os.O_RDONLY)
assert subprocess.run([program], stdin=folder, stdout=subprocess.DEVNULL).returncode == 1
os.close(folder)
print(f"zcat agrees with gzip: 6 whole files, {tried} damaged ones, 2 failures")
