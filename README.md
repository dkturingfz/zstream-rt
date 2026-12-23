# zstream

A gzip and DEFLATE decoder in [Rattle](https://github.com/anthropics/rattle) that takes its input and gives its
output in parts, with a fixed amount of memory.

**Work in progress. No contract in a `.rt` file has been proved yet.** See the table below.

| Library | What it does |
| --- | --- |
| `//zinflate` | DEFLATE (RFC 1951). `feed` returns `NeedInput`, `NeedOutput`, `Done` or `Invalid`, and can stop between any two bytes. |
| `//crc32` | CRC-32, updated part by part. |
| `//gunzip` | gzip (RFC 1952): every optional header field, and any number of members. Checks CRC32 and ISIZE. |

## What the contracts say

An `Inflate` stands for a function: from the bytes still to come, to the output still to come and the bytes after the
stream. A new one is `inflate`, the reference decoder of Rattle's `examples/zlib`. Each `feed` hands out a prefix of
that output, and leaves a decoder that stands for the rest:

    old (input ++ rest) ≡ prepend (take wrote out) (new (drop read input ++ rest))

So the parts together are what the reference gives for the whole input, however it was cut. `Gunzip` is the same, with
`gunzip/specs/Reference.antt` as its reference.

## What is checked

| | State |
| --- | --- |
| References for CRC-32 and gzip | Checked by AnTT, and tried on known answers |
| An update of the CRC by parts is one by the whole | Proved, of the reference |
| Stopping at any point of a DEFLATE stream and going on gives what the reference gives | Proved, of the model |
| Each step of the DEFLATE decoder, loading bits, handing out output and sliding the window | Proved, of the model |
| Each byte of a gzip file, and one member after another | Proved, of the model |
| The Rattle code meets its contracts | **Not yet** |

## gzip and bgzip

Both work, through the same decoder. A `bgzip` file is a gzip file of many small members, each with its size in an extra
field, and an empty member at its end. The decoder reads it from start to end. It doesn't use those sizes, so it has no
random access (`.gzi`) and decodes no blocks in parallel. It also doesn't say whether the empty member at the end is
there: without it the file is still valid gzip.

## Strictness

`Gunzip` refuses anything after the last member that isn't another member, zero padding included. It also refuses
reserved flags and a wrong header CRC. `gzip` itself is more lenient about padding.

## Building

It needs a checkout of Rattle whose compiler has been built, at `third_party/rattle`. The versions of everything else
are in `.bazelversion` and `MODULE.bazel`.

## Licence

Apache-2.0. See `LICENSE`.
