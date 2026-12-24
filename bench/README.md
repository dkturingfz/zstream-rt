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
| binary.1.gz | 422 | 200 | 311 | 341 |
| binary.6.gz | 499 | 226 | 395 | 424 |
| binary.9.gz | 495 | 231 | 369 | 448 |
| json.1.gz | 901 | 379 | 550 | 685 |
| json.6.gz | 650 | 348 | 473 | 552 |
| json.9.gz | 637 | 333 | 498 | 595 |
| members.6.gz | 912 | 363 | 772 | 949 |
| random.1.gz | 4592 | 2226 | 4079 | 4655 |
| random.6.gz | 4578 | 2269 | 4132 | 5742 |
| random.9.gz | 4973 | 2340 | 4311 | 6026 |
| repeat.1.gz | 8001 | 3265 | 6813 | 13015 |
| repeat.6.gz | 6269 | 1603 | 1277 | 1113 |
| repeat.9.gz | 6061 | 1525 | 1322 | 1282 |
| source.1.gz | 899 | 328 | 690 | 849 |
| source.6.gz | 1006 | 385 | 796 | 1013 |
| source.9.gz | 1008 | 389 | 818 | 1002 |

The machine is shared, and the same program may differ by 10% from one table to the next. On ordinary
files zstream is as fast as the native build of zlib-rs, or up to a quarter faster. `random` is stored blocks, where that
build is up to 40% faster. It copies the window and computes the CRC in one go, which zstream does one after the other,
and zstream's CRC clears a buffer and reduces what is left in it to 32 bits at each call.

A small file needs its tables all the same, which is why zstream is slower there. This is JSON as one member, with a new
decoder each time, in microseconds. Each number is the least of 20 medians of 600 runs:

| Bytes | zstream | zlib | zlib-rs | zlib-rs, native |
| ---: | ---: | ---: | ---: | ---: |
| 200 | 1.8 | 1.8 | 1.5 | 1.4 |
| 1000 | 3.1 | 3.4 | 2.7 | 2.7 |
| 4000 | 6.2 | 8.2 | 6.1 | 6.1 |
| 16000 | 18.1 | 25.6 | 18.1 | 17.9 |

From 2 KiB on the CRC uses no tables: each byte is added to four later ones, 32 at a time, by a sparse multiple of the
polynomial, and only the last 608 bytes of these sums go through the tables. A Huffman code of up to ten bits is found in
one look at a table, with what its symbol stands for and how many extra bits follow, and longer ones by a search. Up to
three literals and a match are decoded from a word that is filled up from eight bytes of input at a time, while there are
as many. Output is handed out about every 16 KiB, while the caches still have it. Stored blocks go straight
from the input to the output, and only their last 32 KiB to the window. A window begins with 8 KiB and becomes
32 KiB and then 160 KiB when it is full, so small files need less memory to clear.
