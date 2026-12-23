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
| binary.1.gz | 332 | 213 | 389 |
| binary.6.gz | 403 | 248 | 465 |
| binary.9.gz | 412 | 246 | 471 |
| json.1.gz | 731 | 401 | 718 |
| json.6.gz | 562 | 366 | 611 |
| json.9.gz | 565 | 375 | 623 |
| members.6.gz | 795 | 441 | 1003 |
| random.1.gz | 2748 | 3160 | 5206 |
| random.6.gz | 2706 | 3148 | 5292 |
| random.9.gz | 2714 | 3047 | 5622 |
| repeat.1.gz | 3582 | 3795 | 8292 |
| repeat.6.gz | 3239 | 2260 | 1616 |
| repeat.9.gz | 3262 | 2273 | 1669 |
| source.1.gz | 768 | 395 | 894 |
| source.6.gz | 907 | 471 | 1054 |
| source.9.gz | 903 | 464 | 1048 |

The CRC takes sixteen bytes at a time, from tables. A Huffman code of up to ten bits is found in one look at a table,
with what its symbol stands for and how many extra bits follow, and longer ones by a search. Literals and matches are
decoded from a word that is filled up from eight bytes of input at a time, while there are as many.
