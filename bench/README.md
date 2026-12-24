# Benchmark

Decoding of gzip, against zlib 1.4 and zlib-rs 0.6.6. A driver is run as `DRIVER RUNS FILE...`. It loads each file,
decodes it with input and output buffers of 64 KiB, checksum included, and prints the path, the nanoseconds and the
output's length for each run. `run.py` runs the drivers in turns and prints the medians.

- `//bench/rattle` is this repository's.
- `zlib.c` is zlib's, built with `gcc -O3`. Linked with the static library of `libz-rs-sys-cdylib` instead, it is
  zlib-rs's. That is a release build for any x86-64 processor.

## Results

MB/s of output, median of 31 runs, on one Intel Xeon at 2.30 GHz (a shared virtual machine). Each file decodes to 16 MiB.
The number in a name is the level. `members` is `source` as members of 65280 bytes each. The files aren't kept here.

| File | zstream | zlib | zlib-rs |
| --- | ---: | ---: | ---: |
| binary.1.gz | 399 | 206 | 343 |
| binary.6.gz | 488 | 217 | 416 |
| binary.9.gz | 483 | 213 | 402 |
| json.1.gz | 901 | 349 | 636 |
| json.6.gz | 626 | 324 | 519 |
| json.9.gz | 655 | 323 | 520 |
| members.6.gz | 1007 | 386 | 884 |
| random.1.gz | 4306 | 2418 | 4488 |
| random.6.gz | 4526 | 2527 | 4520 |
| random.9.gz | 4971 | 2492 | 4715 |
| repeat.1.gz | 8859 | 3249 | 7724 |
| repeat.6.gz | 6921 | 1750 | 1445 |
| repeat.9.gz | 7163 | 1720 | 1506 |
| source.1.gz | 960 | 334 | 764 |
| source.6.gz | 1106 | 398 | 867 |
| source.9.gz | 1090 | 403 | 863 |

The machine is shared, and the same program may differ by 10% from one table to the next. `random` is stored blocks,
where zstream and zlib-rs are as fast as each other within that.

From 2 KiB on the CRC uses no tables: each byte is added to four later ones, 32 at a time, by a sparse multiple of the
polynomial, and only the last 608 bytes of these sums go through the tables. A Huffman code of up to ten bits is found in
one look at a table, with what its symbol stands for and how many extra bits follow, and longer ones by a search. Up to
three literals and a match are decoded from a word that is filled up from eight bytes of input at a time, while there are
as many. Output is handed out about every 16 KiB, while the caches still have it.
