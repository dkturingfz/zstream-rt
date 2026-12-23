# Benchmark

Decoding of gzip, against zlib 1.4 and zlib-rs 0.6.6. A driver is run as `DRIVER RUNS FILE...`. It loads each file,
decodes it with input and output buffers of 64 KiB, checksum included, and prints the path, the nanoseconds and the
output's length for each run. `run.py` runs the drivers in turns and prints the medians.

- `//bench/rattle` is this repository's.
- `zlib.c` is zlib's, built with `gcc -O3`. Linked with the static library of `libz-rs-sys-cdylib` instead, it is
  zlib-rs's. That is a release build for any x86-64 processor.

## Results

MB/s of output, median of 5 runs, on one Intel Xeon at 2.30 GHz (a shared virtual machine). Each file decodes to 16 MiB.
The number in a name is the level. `members` is `source` as members of 65280 bytes each. The files aren't kept here.

| File | zstream | zlib | zlib-rs |
| --- | ---: | ---: | ---: |
| binary.1.gz | 215 | 212 | 373 |
| binary.6.gz | 253 | 240 | 452 |
| binary.9.gz | 257 | 237 | 451 |
| json.1.gz | 405 | 354 | 663 |
| json.6.gz | 362 | 322 | 565 |
| json.9.gz | 360 | 320 | 522 |
| members.6.gz | 483 | 374 | 868 |
| random.1.gz | 1659 | 2111 | 3932 |
| random.6.gz | 1685 | 2226 | 4473 |
| random.9.gz | 1589 | 2834 | 4782 |
| repeat.1.gz | 2095 | 3735 | 7746 |
| repeat.6.gz | 1904 | 1801 | 1604 |
| repeat.9.gz | 1930 | 1767 | 1576 |
| source.1.gz | 468 | 342 | 705 |
| source.6.gz | 548 | 399 | 786 |
| source.9.gz | 546 | 385 | 858 |

The CRC takes eight bytes at a time, from tables. A Huffman code of up to ten bits is found in one look at a table, and
longer ones by a search. Literals and matches are decoded from eight bytes of input at a time while there are as many.
