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
| binary.1.gz | 435 | 216 | 357 | 379 |
| binary.6.gz | 517 | 236 | 441 | 469 |
| binary.9.gz | 529 | 246 | 402 | 477 |
| json.1.gz | 952 | 397 | 608 | 726 |
| json.6.gz | 687 | 363 | 542 | 611 |
| json.9.gz | 683 | 370 | 582 | 644 |
| members.6.gz | 1037 | 441 | 921 | 956 |
| random.1.gz | 4536 | 2620 | 3773 | 4952 |
| random.6.gz | 4673 | 2635 | 3784 | 5016 |
| random.9.gz | 4916 | 2580 | 3854 | 5355 |
| repeat.1.gz | 10267 | 3912 | 7959 | 13721 |
| repeat.6.gz | 7473 | 2278 | 1567 | 1465 |
| repeat.9.gz | 7664 | 2282 | 1484 | 1498 |
| source.1.gz | 1052 | 395 | 809 | 908 |
| source.6.gz | 1206 | 463 | 910 | 1058 |
| source.9.gz | 1207 | 469 | 968 | 1063 |

The machine is shared, and the same program may differ by 10% from one table to the next. On ordinary
files zstream is 8% to 31% faster than the native build of zlib-rs here. That build is faster on `random`, which is stored
blocks, and on `repeat.1`: by 9% and by 34% in this table, and by 22% and by 42% when the two run by turns. It copies the
window while it computes the CRC, for no more than zstream's CRC takes alone. The same was tried here, and was no faster:
zstream's CRC writes its sums to memory already, and a copy in the same loop costs as much as one on its own.

A small file needs its tables all the same, which is why zstream is slower there. This is JSON as one member, with a new
decoder each time, in microseconds. Each number is the least of 20 medians of 600 runs:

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
