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
| binary.1.gz | 85 | 209 | 385 |
| binary.6.gz | 76 | 228 | 453 |
| binary.9.gz | 74 | 206 | 461 |
| json.1.gz | 103 | 335 | 692 |
| json.6.gz | 107 | 317 | 606 |
| json.9.gz | 112 | 326 | 624 |
| members.6.gz | 149 | 450 | 1013 |
| random.1.gz | 1488 | 2661 | 4081 |
| random.6.gz | 1606 | 2798 | 4796 |
| random.9.gz | 1488 | 2970 | 5069 |
| repeat.1.gz | 1483 | 3999 | 8794 |
| repeat.6.gz | 1393 | 2287 | 1647 |
| repeat.9.gz | 1351 | 2263 | 1675 |
| source.1.gz | 133 | 391 | 875 |
| source.6.gz | 165 | 467 | 1027 |
| source.9.gz | 170 | 474 | 1038 |

The CRC takes eight bytes at a time, from tables. Huffman codes are still read without tables.
