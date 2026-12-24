# Benchmark

Decoding of gzip (`.gz`) and of the zlib format (`.zz`), against zlib 1.4 and zlib-rs 0.6.6. A driver is run as
`DRIVER RUNS FILE...`. It loads each file, decodes it with input and output buffers of 64 KiB, checksum included, and
prints the path, the nanoseconds and the output's length for each run. `run.py` runs the drivers in turns and prints
the medians.

- `//bench/rattle` is this repository's.
- `zlib.c` is zlib's, built with `gcc -O3`. Linked with the static library of `libz-rs-sys-cdylib` instead, it is
  zlib-rs's. That is a release build for any x86-64 processor, or with `-C target-cpu=native` in the last column.

The last column is the fair one: Rattle's code needs AVX2 and BMI2, and takes no other way on older processors.

## Results

MB/s of output, median of 25 runs, on one Intel Xeon at 2.30 GHz (a shared virtual machine). Each file decodes to 16
MiB. The number in a name is the level. `members` is `source` as members of 65280 bytes each. The files aren't kept
here.

| File | zstream | zlib | zlib-rs | zlib-rs, native |
| --- | ---: | ---: | ---: | ---: |
| binary.1.gz | 397 | 217 | 362 | 386 |
| binary.6.gz | 448 | 238 | 413 | 445 |
| binary.9.gz | 475 | 236 | 433 | 430 |
| json.1.gz | 903 | 381 | 649 | 649 |
| json.6.gz | 623 | 338 | 554 | 542 |
| json.9.gz | 636 | 344 | 530 | 563 |
| members.6.gz | 1032 | 381 | 851 | 953 |
| random.1.gz | 5119 | 2540 | 4049 | 5253 |
| random.6.gz | 5220 | 2552 | 3901 | 5598 |
| random.9.gz | 5903 | 2537 | 4037 | 6197 |
| repeat.1.gz | 10811 | 3868 | 7494 | 15597 |
| repeat.6.gz | 7952 | 2053 | 1490 | 1471 |
| repeat.9.gz | 8104 | 2129 | 1452 | 1462 |
| source.1.gz | 1030 | 334 | 727 | 884 |
| source.6.gz | 1198 | 398 | 848 | 1061 |
| source.9.gz | 1198 | 420 | 839 | 1031 |
| binary.6.zz | 491 | 229 | 383 | 456 |
| json.6.zz | 658 | 328 | 563 | 607 |
| random.6.zz | 4865 | 2073 | 4874 | 5198 |
| repeat.1.zz | 9615 | 2962 | 13891 | 13739 |
| source.6.zz | 1189 | 423 | 932 | 1037 |

The machine is shared, and the same program may differ by 10% from one table to the next. When the two run by turns,
zstream is 3% to 12% faster than the native build of zlib-rs on ordinary files, in either format. That build is faster
on `random`, which is stored blocks, by 31% as gzip and 36% as zlib, and on `repeat.1`, by 39% and 57%. A program that
has only `Gunzip` decodes gzip about 5% faster than this driver, whose two formats share a decoder.

For gzip, zlib-rs copies the window while it computes the CRC, for no more than zstream's CRC takes alone. The same
was tried here, and was no faster: zstream's CRC writes its sums to memory already, and a copy in the same loop costs
as much as one on its own.

A small file needs its tables all the same, which is why zstream is slower there. This is JSON as one member, with a
new decoder each time, in microseconds. Each number is the least of 20 medians of 600 runs:

| Bytes | zstream | zlib | zlib-rs | zlib-rs, native |
| ---: | ---: | ---: | ---: | ---: |
| 200 | 1.9 | 1.8 | 1.4 | 1.4 |
| 1000 | 3.0 | 3.4 | 2.7 | 2.7 |
| 4000 | 6.3 | 8.2 | 6.1 | 6.1 |
| 16000 | 18.1 | 25.7 | 17.5 | 18.0 |

From 2 KiB on the CRC uses no tables: each byte is added to four later ones, 32 at a time, by a sparse multiple of the
polynomial, and only the last 608 bytes of these sums go through the tables. Once 32 KiB come in one call, each byte
is added to three later ones, and the sums are kept from call to call in a buffer of 20 KiB. They are reduced to 32
bits when the CRC is asked for. A Huffman code of up to ten bits is found in one look at a table, with what its symbol
stands for and how many extra bits follow, and longer ones by a search. Up to three literals and a match are decoded
from a word that is filled up from eight bytes of input at a time, while there are as many. Output is handed out about
every 16 KiB, while the caches still have it. Stored blocks go straight from the input to the output, and only their
last 32 KiB to the window. A window begins with 8 KiB and becomes 32 KiB and then 160 KiB when it is full, so small
files need less memory to clear.

Adler-32 takes rows of 32 bytes. It adds up each column, and what these sums were before each row, and takes
remainders once in 32 KiB.
