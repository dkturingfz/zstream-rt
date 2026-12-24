# zstream

A gzip, zlib and DEFLATE decoder in [Rattle](https://github.com/anthropics/rattle) that takes its input and gives its
output in parts, with at most about 220 KiB of memory. It is a general library: it knows nothing of what the data is.

Every library here meets its contracts, by proof. On ordinary gzip files it is about twice as fast as zlib or more, and
about a tenth faster than zlib-rs built for the same processor. It is slower than that build on stored blocks, and on
files of a few KiB or less. See [`bench`](bench/README.md). The zlib format is slower than gzip here, as Adler-32 is taken
a byte at a time: that adds about 1.5 ns for each byte of output.

| Library | What it does |
| --- | --- |
| `//zinflate` | DEFLATE (RFC 1951). `feed` returns `NeedInput`, `NeedOutput`, `Done` or `Invalid`, and can stop between any two bytes. |
| `//crc32` | CRC-32, updated part by part. |
| `//gunzip` | gzip (RFC 1952): every optional header field, and any number of members. Checks CRC32 and ISIZE. |
| `//adler32` | Adler-32, updated part by part. |
| `//unzlib` | The zlib format (RFC 1950). Checks the header and Adler-32. What comes after the stream is left to the caller. |

`//unpack` is an example that decodes standard input to standard output. Its own loop has no contract.

## What the contracts say

An `Inflate` stands for a function: from the bytes still to come, to the output still to come and the bytes after the
stream. A new one is `inflate`, the reference decoder of Rattle's `examples/zlib`. Each `feed` hands out a prefix of
that output, and leaves a decoder that stands for the rest:

    old (input ++ rest) ≡ prepend (take wrote out) (new (drop read input ++ rest))

So the parts together are what the reference gives for the whole input, however it was cut. `Gunzip` is the same, with
`gunzip/specs/Reference.antt` as its reference. `Gunzip::is_complete` says whether the file may end where the decoder
stands. `Unzlib`'s reference is `Zlib.stream`, of Rattle's `examples/zlib`.

## What is checked

| | State |
| --- | --- |
| References for CRC-32 and gzip | Checked by AnTT, and tried on known answers |
| An update of a checksum by parts is one by the whole | Proved, of the reference |
| Stopping at any point of a DEFLATE stream and going on gives what the reference gives | Proved, of the model |
| Each step of the DEFLATE decoder, loading bits, handing out output and sliding the window | Proved, of the model |
| Each byte of a gzip file, and one member after another | Proved, of the model |
| Each byte of a zlib stream's header and checksum | Proved, of the model |
| The Rattle code of all five libraries meets its contracts, and ends | Proved: `bazel build` accepts it |
| The program `//unpack`, against Python's zlib | Tried on random streams with `unpack/differential.py` |

## Many members

A gzip file may be many members, one after another, and the output is theirs together. The decoder reads them from start
to end. It has no random access and decodes no members in parallel. Files from tools that write many small members, such
as `bgzip`, need nothing special.

## Strictness

`Gunzip` refuses anything after the last member that isn't another member, zero padding included. It also refuses
reserved flags and a wrong header CRC. `gzip` itself is more lenient about padding.

`Unzlib` refuses a preset dictionary. Both refuse a checksum at its first wrong byte, where zlib waits for all of it.

## Building

It runs on x86-64 Linux, on a processor with AVX2 and BMI2. There is no check for these: on an older one it stops with an
illegal instruction.

It needs a checkout of Rattle at `third_party/rattle`, whose compiler has been built with its `bootstrap.sh`. The proofs
use lemmas of its examples, so another commit may not do. This one was used:

    3237c1496bb7566637d2bacf51c67d8c984d4e56

The versions of everything else are in `.bazelversion` and `MODULE.bazel`. A build checks the proofs, and fails if one
doesn't hold:

    bazel build //zinflate //gunzip //unzlib //crc32 //adler32

## Licence

Apache-2.0. See `LICENSE`.
