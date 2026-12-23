# Benchmark

Decoding of gzip, against zlib 1.4 and zlib-rs 0.6.6. A driver is run as `DRIVER RUNS FILE...`. It loads each file,
decodes it with input and output buffers of 64 KiB, checksum included, and prints the path, the nanoseconds and the
output's length for each run. `run.py` runs the drivers in turns and prints the medians.

- `//bench/rattle` is this repository's.
- `zlib.c` is zlib's, built with `gcc -O3`. Linked with the static library of `libz-rs-sys-cdylib` instead, it is
  zlib-rs's. That is a release build for any x86-64 processor.

## Results

MB/s of output, median of 7 runs, on one Intel Xeon at 2.30 GHz (a shared virtual machine). Each file decodes to 16 MiB.
The number in a name is the level. `members` is `source` as members of 65280 bytes each. The files aren't kept here.

| File | zstream | zlib | zlib-rs |
| --- | ---: | ---: | ---: |
| binary.1.gz | 46 | 201 | 316 |
| binary.6.gz | 49 | 206 | 363 |
| binary.9.gz | 50 | 220 | 367 |
| json.1.gz | 61 | 300 | 564 |
| json.6.gz | 60 | 306 | 471 |
| json.9.gz | 61 | 288 | 484 |
| members.6.gz | 67 | 357 | 854 |
| random.1.gz | 112 | 2555 | 4123 |
| random.6.gz | 111 | 2784 | 4740 |
| random.9.gz | 111 | 2274 | 4974 |
| repeat.1.gz | 111 | 2304 | 7972 |
| repeat.6.gz | 111 | 1266 | 1330 |
| repeat.9.gz | 110 | 1309 | 1426 |
| source.1.gz | 66 | 306 | 787 |
| source.6.gz | 72 | 348 | 914 |
| source.9.gz | 74 | 352 | 893 |

Nothing here has been made fast yet: the CRC goes bit by bit, and codes are read without tables.
