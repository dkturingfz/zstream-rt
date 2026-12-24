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
| binary.1.gz | 978 | 223 | 389 | 404 |
| binary.6.gz | 1050 | 247 | 456 | 482 |
| binary.9.gz | 1052 | 251 | 459 | 489 |
| json.1.gz | 1961 | 392 | 704 | 751 |
| json.6.gz | 1866 | 367 | 603 | 635 |
| json.9.gz | 1750 | 376 | 620 | 655 |
| members.6.gz | 1951 | 447 | 998 | 1010 |
| random.1.gz | 6823 | 3200 | 4874 | 7402 |
| random.6.gz | 6862 | 3274 | 4900 | 7644 |
| random.9.gz | 7261 | 3152 | 5195 | 8066 |
| repeat.1.gz | 8165 | 4010 | 8536 | 14149 |
| repeat.6.gz | 6978 | 2275 | 1623 | 1466 |
| repeat.9.gz | 7321 | 2272 | 1665 | 1506 |
| source.1.gz | 1997 | 396 | 874 | 921 |
| source.6.gz | 2322 | 467 | 1012 | 1080 |
| source.9.gz | 2343 | 473 | 1040 | 1078 |
| binary.6.zz | 1041 | 244 | 468 | 483 |
| json.6.zz | 1846 | 357 | 625 | 634 |
| random.6.zz | 6622 | 2427 | 6822 | 7487 |
| repeat.1.zz | 8694 | 2996 | 14668 | 14827 |
| source.6.zz | 2304 | 451 | 1072 | 1066 |

The machine is shared, and the same program may differ by 10% from one table to the next. On ordinary files zstream is
1.9 to 2.9 times as fast as the native build of zlib-rs, in either format. That build is faster on `random`, which is
stored blocks, by 8% to 13%, and on `repeat.1`, whose matches are nearly all of 258 bytes, by 71% and 73%.

For gzip, zlib-rs copies the window while it computes the CRC, for no more than zstream's CRC takes alone. The same
was tried here, and was no faster: zstream's CRC writes its sums to memory already, and a copy in the same loop costs
as much as one on its own.

On small files, making the decoder and its tables takes much of the time. This is JSON as one member, in microseconds.
`reused` is one decoder, with `reset` before each file; the others make a new one each time. Each number is the least of
20 medians of 600 runs:

| Bytes | zstream | zstream, reused | zlib | zlib-rs | zlib-rs, native |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 200 | 1.7 | 1.6 | 1.8 | 1.4 | 1.4 |
| 1000 | 2.8 | 2.7 | 3.4 | 2.7 | 2.7 |
| 4000 | 4.6 | 4.5 | 8.2 | 6.1 | 6.0 |
| 16000 | 11.0 | 10.0 | 25.6 | 17.8 | 17.8 |

From 2 KiB on the CRC uses no tables: each byte is added to four later ones, 32 at a time, by a sparse multiple of the
polynomial, and only the last 608 bytes of these sums go through the tables. Once 32 KiB come in one call, each byte
is added to three later ones, and the sums are kept from call to call in a buffer of 20 KiB. They are reduced to 32
bits when the CRC is asked for.

The table for literals and lengths is looked up by up to 12 bits. An entry is up to two literals, or a whole match,
length and distance, of up to 32 bytes that doesn't overlap itself, or else a length. The first two kinds are taken in
the same way, without a branch between them. Longer codes are found by a search. The tables are made for the first block
that has codes, with 9 bits, or up to 12 when there is so much input or output that they repay it. How many bits a block
uses goes by the length of the code of its end, which tells how many symbols it has. The bytes are taken eight at a
time, while there are as many. All this is from Rattle's `examples/zlib`, which decodes a whole stream at once. Here it
stops before what it can't take whole, and the decoder goes on step by step until there is more. The header of a block's
codes is taken at once too, if the input has it and eight bytes more. The tables of the fixed codes are made by the
compiler and only copied, which takes a zlib stream of 20 bytes from 2.3 to 0.55 microseconds.

The first call decodes straight into `out`, and keeps only the last 32 KiB of it in a window, or nothing if the stream
ends there. After that, output goes through the window and is handed out about every 16 KiB, while the caches still have
it. Stored blocks go straight from the input to the output, and only their last 32 KiB to the window. A window has 8, 32
or 160 KiB, no more than it has to hold at the time, so small files need less memory to clear.

Adler-32 takes 32 KiB at a time as eight rows. It adds up each column, and from these sums it gets both of its own, with
remainders once for all.
