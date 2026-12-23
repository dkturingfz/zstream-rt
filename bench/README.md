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
| binary.1.gz | 231 | 208 | 337 |
| binary.6.gz | 279 | 230 | 437 |
| binary.9.gz | 303 | 231 | 430 |
| json.1.gz | 372 | 350 | 664 |
| json.6.gz | 376 | 338 | 581 |
| json.9.gz | 393 | 306 | 589 |
| members.6.gz | 515 | 402 | 970 |
| random.1.gz | 1711 | 2613 | 4637 |
| random.6.gz | 1896 | 2751 | 4718 |
| random.9.gz | 1962 | 2726 | 4719 |
| repeat.1.gz | 2727 | 3834 | 8231 |
| repeat.6.gz | 2431 | 2236 | 1463 |
| repeat.9.gz | 2325 | 2236 | 1633 |
| source.1.gz | 472 | 393 | 848 |
| source.6.gz | 568 | 448 | 1012 |
| source.9.gz | 657 | 417 | 1025 |

The CRC takes sixteen bytes at a time, from tables. A Huffman code of up to ten bits is found in one look at a table, and
longer ones by a search. Literals and matches are decoded from eight bytes of input at a time while there are as many.
