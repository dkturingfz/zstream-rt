# Benchmark

Decoding of gzip, against zlib 1.4 and zlib-rs 0.6.6. A driver is run as `DRIVER RUNS FILE...`. It loads each file,
decodes it with input and output buffers of 64 KiB, checksum included, and prints the path, the nanoseconds and the
output's length for each run. `run.py` runs the drivers in turns and prints the medians.

- `//bench/rattle` is this repository's.
- `zlib.c` is zlib's, built with `gcc -O3`. Linked with the static library of `libz-rs-sys-cdylib` instead, it is
  zlib-rs's. That is a release build for any x86-64 processor, or with `-C target-cpu=native` in the last column.

The last column is the fair one: Rattle's code needs AVX2 and BMI2, and takes no other way on older processors.

## Results

MB/s of output, median of 25 runs, on one Intel Xeon at 2.30 GHz (a shared virtual machine). Each file decodes to 16 MiB.
The number in a name is the level. `members` is `source` as members of 65280 bytes each. The files aren't kept here.

| File | zstream | zlib | zlib-rs | zlib-rs, native |
| --- | ---: | ---: | ---: | ---: |
| binary.1.gz | 417 | 207 | 339 | 379 |
| binary.6.gz | 499 | 227 | 401 | 433 |
| binary.9.gz | 505 | 229 | 423 | 427 |
| json.1.gz | 920 | 373 | 682 | 661 |
| json.6.gz | 600 | 321 | 575 | 538 |
| json.9.gz | 665 | 323 | 544 | 583 |
| members.6.gz | 1018 | 393 | 863 | 892 |
| random.1.gz | 4545 | 2495 | 4486 | 5991 |
| random.6.gz | 4987 | 2578 | 4420 | 6278 |
| random.9.gz | 5232 | 2704 | 4696 | 6721 |
| repeat.1.gz | 9010 | 3297 | 7338 | 13437 |
| repeat.6.gz | 6793 | 1769 | 1389 | 1286 |
| repeat.9.gz | 6998 | 1955 | 1360 | 1199 |
| source.1.gz | 966 | 383 | 786 | 788 |
| source.6.gz | 1139 | 427 | 912 | 950 |
| source.9.gz | 1152 | 439 | 854 | 929 |

The machine is shared, and the same program may differ by 10% from one table to the next. On ordinary
files zstream is a little ahead of both builds of zlib-rs. `random` is stored blocks, where the native build is a third
faster than zstream, or more.

Small files are slow, as each needs its tables. This is JSON as one member, with a new decoder each time, in microseconds:

| Bytes | zstream | zlib | zlib-rs | zlib-rs, native |
| ---: | ---: | ---: | ---: | ---: |
| 200 | 7.1 | 2.2 | 1.8 | 1.7 |
| 1000 | 8.7 | 4.4 | 3.3 | 3.5 |
| 4000 | 10.6 | 8.6 | 6.2 | 6.4 |
| 16000 | 22.4 | 29.4 | 20.5 | 18.5 |

From 2 KiB on the CRC uses no tables: each byte is added to four later ones, 32 at a time, by a sparse multiple of the
polynomial, and only the last 608 bytes of these sums go through the tables. A Huffman code of up to ten bits is found in
one look at a table, with what its symbol stands for and how many extra bits follow, and longer ones by a search. Up to
three literals and a match are decoded from a word that is filled up from eight bytes of input at a time, while there are
as many. Output is handed out about every 16 KiB, while the caches still have it.
