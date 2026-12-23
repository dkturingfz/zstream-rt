# Benchmark

Decoding of gzip, against zlib 1.4 and zlib-rs 0.6.6. A driver is run as `DRIVER RUNS FILE...`. It loads each file,
decodes it with input and output buffers of 64 KiB, checksum included, and prints the path, the nanoseconds and the
output's length for each run. `run.py` runs the drivers in turns and prints the medians.

- `//bench/rattle` is this repository's.
- `zlib.c` is zlib's, built with `gcc -O3`. Linked with the static library of `libz-rs-sys-cdylib` instead, it is
  zlib-rs's. That is a release build for any x86-64 processor.

## Results

MB/s of output, median of 11 runs, on one Intel Xeon at 2.30 GHz (a shared virtual machine). Each file decodes to 16 MiB.
The number in a name is the level. `members` is `source` as members of 65280 bytes each. The files aren't kept here.

| File | zstream | zlib | zlib-rs |
| --- | ---: | ---: | ---: |
| binary.1.gz | 326 | 218 | 379 |
| binary.6.gz | 402 | 244 | 439 |
| binary.9.gz | 396 | 247 | 445 |
| json.1.gz | 725 | 396 | 673 |
| json.6.gz | 558 | 363 | 585 |
| json.9.gz | 532 | 365 | 569 |
| members.6.gz | 723 | 437 | 965 |
| random.1.gz | 2785 | 2812 | 4598 |
| random.6.gz | 2663 | 2852 | 4755 |
| random.9.gz | 2652 | 2836 | 4825 |
| repeat.1.gz | 3864 | 3758 | 8270 |
| repeat.6.gz | 3454 | 2208 | 1631 |
| repeat.9.gz | 3499 | 2182 | 1625 |
| source.1.gz | 778 | 376 | 858 |
| source.6.gz | 881 | 444 | 1011 |
| source.9.gz | 882 | 437 | 1002 |

The CRC goes over four words at once, by itself, so that none waits for another. A Huffman code of up to
ten bits is found in one look at a table, with what its symbol stands for and how many extra bits follow, and longer ones
by a search. Literals and matches are decoded from a word that is filled up from eight bytes of input at a time, while
there are as many. `random` is stored blocks: most of its time goes to the CRC.
