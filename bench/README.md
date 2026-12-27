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
| 200 | 1.6 | 1.5 | 1.8 | 1.4 | 1.4 |
| 1000 | 2.7 | 2.7 | 3.4 | 2.7 | 2.7 |
| 4000 | 4.7 | 4.4 | 8.2 | 6.1 | 6.0 |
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
compiler and only copied, which takes a zlib stream of 20 bytes from 2.3 to 0.44 microseconds.

The first call decodes straight into `out`, and keeps only the last 32 KiB of it in a window, or nothing if the stream
ends there. After that, output goes through the window and is handed out about every 16 KiB, while the caches still have
it. Stored blocks go straight from the input to the output, and only their last 32 KiB to the window. A window has 8, 32
or 160 KiB, no more than it has to hold at the time, so small files need less memory to clear.

Adler-32 takes 32 KiB at a time as eight rows. It adds up each column, and from these sums it gets both of its own, with
remainders once for all.

# Benchmark of the encoder

Raw DEFLATE, against the same two libraries, with a new encoder and input and output buffers of 64 KiB for each run. A
driver of encoders is run as `DRIVER LEVEL RUNS FILE...`, and prints the length of what it wrote.

- `//bench/encode` is this repository's.
- `deflate.c` is zlib's, or zlib-rs's, built like `zlib.c`.
- `encode.py` runs the drivers in turns, and prints a table for all files and one for each.

The files are eight of 1.4 to 3 MiB: programs, C headers, JavaScript, Python and its bytecode, JSON, XML and
documentation. They aren't kept here. Size is the mean over the files, next to zlib at level 6. MB/s are of input, for all
files together, median of 7 runs on the machine above:

| Encoder | Level | Size | MB/s |
| --- | ---: | ---: | ---: |
| zlib | 1 | 122.4% | 117 |
| zlib | 6 | 100.0% | 38 |
| zlib | 9 | 99.0% | 12 |
| zlib-rs, native | 1 | 147.1% | 322 |
| zlib-rs, native | 2 | 117.6% | 172 |
| zlib-rs, native | 3 | 109.1% | 142 |
| zlib-rs, native | 4 | 106.1% | 120 |
| zlib-rs, native | 5 | 103.4% | 108 |
| zlib-rs, native | 6 | 102.6% | 89 |
| zlib-rs, native | 7 | 100.0% | 61 |
| zlib-rs, native | 8 | 99.7% | 35 |
| zlib-rs, native | 9 | 99.0% | 39 |
| zstream | 1 | 117.9% | 406 |
| zstream | 6 | 99.3% | 188 |
| zstream | 7 | 98.4% | 170 |
| zstream | 8 | 96.9% | 123 |
| zstream | 9 | 96.5% | 90 |
| zstream | 10 | 95.8% | 67 |

On these files zstream at level 6 is faster than zlib-rs at any level but 1, and its output is smaller than at any but
9. At level 7 it is smaller than all of them. At level 1 it is smaller than zlib-rs at level 1 on each file, by 20% in the
mean, and 1.3 times as fast: 1.7 times on machine code, and 0.99 times on the XML. On twelve other files, of as many kinds, it
was 23% smaller and 1.3 times as fast, and the slowest was CSS, at 0.99 times. On 85 files, with those that level 1 was
tuned on, it was slower on three, at 0.94 times or more. The other build of
zlib-rs was tried at level 6, and is as fast as the native one.

16 MiB that don't compress, and 16 MiB of nothing but repeats, as MB/s and the size next to the input:

| File | zlib 6 | zlib-rs 1, native | zlib-rs 6, native | zlib-rs 9, native | zstream 1 | zstream 6 | zstream 10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 55, 100.03% | 107, 105.47% | 55, 100.03% | 53, 100.03% | 835, 100.01% | 419, 100.01% | 260, 100.01% |
| repeat | 437, 0.24% | 4236, 1.07% | 3553, 0.53% | 887, 0.24% | 4756, 0.66% | 2817, 0.26% | 2702, 0.26% |

On repeats zlib-rs is 1.2 times as fast as zstream at level 6, for twice the bytes. At level 1 they are about as fast, and
zstream's output is smaller. From level 6 on, where the input repeats at the last match's distance for 1 KiB or more, zstream
takes the longest matches without planning. So a period of 32 KiB or less is fast, but in one of 100 bytes with a byte
changed every 2 KB it gets to 640 MB/s, and zlib-rs to 1835 for 1.6 times the bytes.

This is the start of the JavaScript file, in microseconds and bytes, the least of 5 medians of 200 runs. `reused` is one
encoder with `reset` before each run:

| Bytes | zlib 6 | zlib-rs 1, native | zlib-rs 6, native | zlib-rs 9, native | zstream 1 | zstream 6 | zstream 6, reused | zstream 10 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 20 | 19, 22 | 7, 22 | 10, 22 | 10, 22 | 4, 22 | 9, 22 | 6, 22 | 11, 22 |
| 200 | 20, 120 | 8, 128 | 12, 120 | 12, 120 | 5, 122 | 11, 121 | 7, 121 | 13, 119 |
| 1000 | 22, 245 | 8, 294 | 15, 245 | 16, 245 | 6, 249 | 13, 244 | 10, 244 | 19, 242 |
| 4000 | 39, 1126 | 13, 1480 | 27, 1130 | 34, 1125 | 12, 1200 | 27, 1117 | 23, 1117 | 45, 1109 |
| 16000 | 219, 3430 | 30, 5027 | 98, 3445 | 186, 3427 | 29, 3947 | 78, 3452 | 76, 3452 | 201, 3354 |
| 64000 | 1480, 15130 | 131, 22695 | 726, 15202 | 1477, 15081 | 130, 17566 | 356, 15161 | 361, 15161 | 1024, 14671 |

When the whole stream comes before the first block is written, its tables are only as large as it needs. So a short stream
doesn't pay for clearing the tables of a long one. After a flush, or 160 KiB, they have their full size.
