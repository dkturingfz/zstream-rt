# zstream

A decoder of gzip, zlib and DEFLATE in [Rattle](https://github.com/anthropics/rattle) that takes its input and gives its
output in parts, with at most about 265 KiB of memory, and an encoder of gzip and zlib that does so too, with up to about 2 MiB.
It is a general library: it knows nothing of what the data is.

Every library here meets its contracts, by proof. On ordinary files the decoder is four to five times as fast as zlib, and 1.9 to
2.9 times as fast as zlib-rs built for the same processor. It is slower than that build on stored blocks, on very
repetitive data of some kinds, and on files below about 1 KiB. See [`bench`](bench/README.md).

| Library | What it does |
| --- | --- |
| `//zinflate` | DEFLATE (RFC 1951). `feed` returns `NeedInput`, `NeedOutput`, `Done` or `Invalid`, and can stop between any two bytes. |
| `//symbols` | The symbols of a DEFLATE block, by tables. `//zinflate` uses it. |
| `//crc32` | CRC-32, updated part by part. |
| `//gunzip` | gzip (RFC 1952): every optional header field, and any number of members. Checks CRC32 and ISIZE, and returns `Mismatch` if only these are wrong. |
| `//adler32` | Adler-32, updated part by part. |
| `//unzlib` | The zlib format (RFC 1950). Checks the header and Adler-32, and returns `Mismatch` if only that is wrong. What comes after the stream is left to the caller. |
| `//zdeflate` | A DEFLATE encoder. `feed` takes input, and flushes or ends the stream if asked. `//zencode` uses it. |
| `//zencode` | An encoder of a gzip member or a zlib stream, with its header and checksum. |
| `//blocks` | The blocks of a DEFLATE stream, from literals and matches. `//zdeflate` uses it. |

`//unpack` and `//pack` are programs for tests and trials. Their own loops have no contract. [`examples/zcat`](examples/zcat) has one, and
shows how to use the libraries from another module.

## What the contracts say

An `Inflate` stands for a function: from the bytes still to come, to the output still to come and the bytes after the
stream. A new one is `inflate`, the reference decoder of Rattle's `examples/zlib`. Each `feed` hands out a prefix of
that output, and leaves a decoder that stands for the rest:

    old (input ++ rest) ≡ prepend (take wrote out) (new (drop read input ++ rest))

So the parts together are what the reference gives for the whole input, however it was cut. `Gunzip` is the same, with
`gunzip/specs/Reference.antt` as its reference. `Gunzip::is_complete` says whether the file may end where the decoder
stands. `Unzlib`'s reference is `Zlib.stream`, of Rattle's `examples/zlib`.

When `feed` returns `NeedInput`, it holds nothing back: it has handed out all that it decoded, and the bits that are
left are too few for the next step (`Waiting` in each `specs/State.antt`). So what a sender has flushed with zlib's
`Z_SYNC_FLUSH` or `Z_FULL_FLUSH` comes out without more input. That follows from the contracts: `Arrives`, in each
`specs/Flush.antt`, says it for any input that ends where a block does, one that isn't the last, at a whole byte. For
`Z_PARTIAL_FLUSH`, which may end inside of a byte, it isn't claimed.

`Follows`, next to it, is for any status. While all input so far is what the sender has flushed, the output is the start
of its message, and the decoder neither refuses the stream nor takes it for ended.

`Gunzip` and `Unzlib` tell two faults apart. `Mismatch` means that the data was well formed up to its end, and that only
the checksum or the length after it isn't that of the output. It doesn't say which of the two was damaged: a changed bit
often leaves well-formed data with another output. `Blames`, in each `specs/State.antt`, says so by the
reference: with other bytes from the last one on that was read, 8 at most, or 4 for zlib, the same input would have been
valid, and its output what `feed` has given. The one exception is a call that reads nothing, on a decoder that no input
could make valid any more: it may repeat `Mismatch`. A wrong checksum of a gzip header is `Invalid`, as all other faults
are. The contracts don't say that every wrong checksum is a `Mismatch`, only that every `Mismatch` is one.

If no more input can make a stream valid, the contracts don't say when `feed` returns `Invalid` or `Mismatch`, or how much
of the output before the fault it gives. Such a stream never gets to `Done`, and `Gunzip::is_complete` never holds for it. But
this decoder too may first return `NeedInput`: it finds a match that reaches too far back only when it has the whole
distance.

`reset` makes a decoder stand for its reference again, in the memory it has. For many small files that is faster than a
new decoder for each.

## The encoder

A call of `//zdeflate` or `//zencode` is `feed(input, out, ask)`, where `ask` is `More`, `Flush` or `End`. Only
`//zencode` is public.

An encoder may write what it likes, as long as it decodes to its input. So it stands for a relation, not for a function:
`Stands e taken given flushes` says that it may have taken the bytes `taken`, and given `given` for them. `Feeds`, in
`zdeflate/specs/State.antt`, says that each call keeps this, and that

- after `Done`, the reference decodes `given` to `taken`, whatever follows it;
- after `Flushed`, all of `taken` can be decoded, as after zlib's `Z_SYNC_FLUSH`;
- `given` is never longer than n + 6 ⌊n / 1024⌋ + 12 (flushes + 1) bytes for n bytes taken;
- it holds back at most 256 KiB between calls.

`specs/Both.antt` proves that a decoder of `//zinflate` then gives back what the encoder took, at the end and after each
flush. The contract doesn't say that the output is small, or that it is the same however the input is cut.

`//zencode` puts a header before this and a checksum after it, for `Format::Gzip` or `Format::Zlib`. Its contract, in
`zencode/specs/State.antt`, is the same with the references of these formats: after `Done`, `given` is one gzip member or
one zlib stream with the content `taken`, and it is at most 18 or 6 bytes longer than above. `zencode/specs/Both.antt` proves that
`//gunzip` and `//unzlib` give back what it took. The header of gzip has no
comment, and says that the system is unknown. It has a file's name and the time of its last change if
`describe(name, time)` is called before the first `feed`, and is that much longer. The proof is that a decoder reads past them;
`titled` says which bytes they are. `describe` refuses a name with a zero byte, which the format can't hold. For a file of
many members, take an encoder for each, or `reset` it.

It fills a buffer of 160 KiB, writes blocks for what is new in it, and keeps at least the last 32 KiB for matches. How it
finds matches and chooses blocks is from the encoder of Rattle's `examples/zlib`, which takes its whole input at once. Being
cut into parts makes the output about 0.2% longer. These are the levels from 6 to 10. Level 1 has a search of its own, which
looks at one earlier place for each and takes any match. Levels 2 to 5 are the same as 6. The mean over eight files of 1.4 to 3 MiB (programs,
source code, JSON, XML and text), next to level 6 of zlib 1.4 and of zlib-rs 0.6.6, built for the same processor:

| Level | Size, zlib | Speed, zlib | Size, zlib-rs | Speed, zlib-rs |
| --- | ---: | ---: | ---: | ---: |
| 1 | 23.8% larger | 9.7 times | 20.7% larger | 4.1 times |
| 6 | 0.7% smaller | 4.9 times | 3.2% smaller | 2.1 times |
| 8 | 3.1% smaller | 3.2 times | 5.6% smaller | 1.4 times |
| 10 | 4.2% smaller | 1.8 times | 6.6% smaller | 0.75 times |

Next to level 1 of zlib-rs, level 1 is 16% smaller and 1.1 times as fast. That is a mean: on some text that compresses well
it is up to 13% slower. At level 6 it is faster than zlib-rs at any level but 1. On small inputs, from 20 bytes on, it is no
slower than zlib-rs at level 6. On data that repeats itself throughout it has 0.6 to 0.8 of the speed, for fewer bytes.
[`bench`](bench/README.md) has it all. `//pack` takes 1.3 MiB
of memory at level 1, 1.6 MiB at level 6 and 2.1 MiB at level 10, all in all.

## What is checked

| | State |
| --- | --- |
| References for CRC-32 and gzip | Checked by AnTT, and tried on known answers |
| An update of a checksum by parts is one by the whole | Proved, of the reference |
| Stopping at any point of a DEFLATE stream and going on gives what the reference gives | Proved, of the model |
| Each step of the DEFLATE decoder, loading bits, handing out output and sliding the window | Proved, of the model |
| Each byte of a gzip file, and one member after another | Proved, of the model |
| Each byte of a zlib stream's header and checksum | Proved, of the model |
| Each step of the encoder, taking input, writing blocks and sliding the buffer | Proved, of the model |
| What an encoder gives comes out of a `//zinflate` decoder as it went in, at the end and after each flush | Proved, from the contracts |
| What `//zencode` gives comes out of `//gunzip` or `//unzlib` as it went in, at the end and after each flush | Proved, from the contracts |
| The Rattle code of all nine libraries meets its contracts, and ends | Proved: `bazel build` accepts it |
| Where a DEFLATE stream ends, and what it gives, doesn't depend on what comes after it | Proved, of the reference and the model |
| After a `Mismatch`, another checksum and length would have made the input valid | Proved: it is in the contract of `feed` |
| The program `//unpack`, against zlib | Tried on random streams with `unpack/differential.py`, and on all of the fixed codes with `unpack/fixed.py` |
| The program `//pack`, against zlib | Tried on random data with `pack/differential.py` |
| A flushed message has been handed out in full when `feed` returns `NeedInput` | Proved, from the contracts |
| Messages that zlib has flushed come out of `//unpack` at once | Tried with `unpack/flush.py` |
| The program `examples/zcat`, from its reads to its writes | Proved, and tried with its `check.py` |

## Using it from your own module

Put this in your `MODULE.bazel`, with the path of your own checkout of Rattle, its compiler built
([Building](#building) says which commit):

    bazel_dep(name = "zstream", version = "0.2.0")
    git_override(
        module_name = "zstream",
        commit = "43f6da7820ad643375addd8788ff99acb050eb13",  # v0.2.0
        remote = "https://github.com/dkturingfz/zstream-rt.git",
    )

    bazel_dep(name = "rattle")
    local_path_override(
        module_name = "rattle",
        path = "../rattle/rattle",
    )

Then `@zstream//gunzip`, and the other libraries, can stand in the `deps` of a `rattle_library` or `rattle_binary`. Your
first build checks their proofs too, which takes some minutes.

[`examples/zcat`](examples/zcat) is a Bazel module of its own. It uses only what `//gunzip` gives to everyone, and has all
that you need:

- `MODULE.bazel` is as above, but takes zstream from this checkout. Your module has to say where Rattle is, since
  zstream's own `local_path_override` counts only when zstream is the main module. Take the version in `.bazelversion`.
- `src/main.rt` reads, calls `feed` until it returns `NeedInput`, and writes each part.
- `specs/Lib.antt` says what that means for the program's system calls. If it exits with 0, it has read the whole input and
  written just what `gunzip`, the reference, gives for it. At any time before, the output is a
  prefix of what the file decodes to, if it turns out to be valid.
- `proofs` are about 240 lines. `Goes` in `specs` is what each loop keeps, and `proofs/Calls.antt` has the steps. To write
  to something else than a descriptor, replace those.

`parts`, in the same module, does so with `//zinflate` and `//unzlib`. It is smaller: it decodes a stream that comes in
two parts, and proves that the result is the reference's for both together.

`messages` receives messages from a sender that flushes after each. It proves that a call gives the message whole as soon
as its bytes are there, unless `out` has no room for it and a byte more.

`encoding` does the reverse with `//zencode`. One function encodes a whole input, one a file with its name and time,
and one sends a message and flushes. It proves that the references decode the result to what went in, and that an `out` of
one byte more than the bound always has room. Start such a proof with `begins` or `describes`, and take `keeps` of `Feeds` for each call.

In that folder:

    bazel build //:zcat //parts //messages //encoding
    python3 check.py bazel-bin/zcat

## What is public

From version 0.1.0 on, these stay as they are, or a new version says what changed:

| Library | Functions | Names in contracts |
| --- | --- | --- |
| `//gunzip` | `Gunzip`: `new`, `reset`, `feed`, `is_complete`. `Status`, `Progress` | `gunzip`, `prepend`, `Stops`, `Drains`, `Blames`, and those of flushing |
| `//unzlib` | `Unzlib`: `new`, `reset`, `feed`. `Status`, `Progress` | `prepend`, `Stops`, `Drains`, `Blames`, and those of flushing |
| `//zinflate` | `Inflate`: `new`, `reset`, `feed`. `Status`, `Progress` | `prepend`, `Moves.prepend_twice`, `Stops`, `Leaves`, `Local`, `Drains`, and those of flushing |
| `//crc32` | `Crc32`: `new`, `update`, `value` | `ones`, `run`, `run-append`, `crc32` |
| `//adler32` | `Adler32`: `new`, `update`, `value` | `start`, `run`, `run-append`, `value`, `value_is` |
| `//zencode` | `Encoder`: `new`, `reset`, `describe`, `feed`. `Format`, `Ask`, `Status`, `Progress` | `Wrapped` with its `format` and `head`, `begin`, `described`, `begun`, `titled`, `NoZero`, `Describes`, `Stands`, `Feeds`, `Stops`, `Tells`, `Decodes`, `Flushed`, `most`, `around`, and the proofs `begins`, `describes`, `never_more`, `gzip_round_trip`, `gzip_message`, `zlib_round_trip`, `zlib_message` |

The names in contracts are those of each library's `specs`. Those of flushing, since version 0.1.1, are `Flushed`, `Arrives`
and `Follows`, and the proofs of the last two, `arrives` and `follows`. A contract may promise more in a later version, but not less.
What the functions accept and refuse is part of this too, as [Strictness](#strictness) has it.

Version 0.3.0 makes `//zencode` public. The other public libraries are as in 0.2.0. An `Encoder` accepts any
`level`, and that stays so. What isn't promised is what a level does, how long the output is below the bound, and that the same
input gives the same bytes in another version.

Version 0.2.0 has a new `Mismatch` in the `Status` of `//gunzip` and `//unzlib`, for what was `Invalid` before, and
`//unzlib` has a `Status` and a `Progress` of its own in place of `//zinflate`'s. So a `match` on these needs a new arm, and
code that names the types for `//unzlib` has to take them from there. What is accepted and what is decoded are the same.

All else may change at any time, even where the language lets you name it:

- `//zdeflate`, `//symbols` and `//blocks`, which are there for the other libraries, and the other fields of `Wrapped`
- The programs `//unpack`, `//pack`, `//bench/rattle` and `//bench/encode`
- `State` and `Mode` of `//gunzip` and `//unzlib`, and all other `specs` and `proofs`. `Drains` rests on some of these:
  that no output is held back stays, but not how it is put.
- Speed, and how much memory is used

The references `inflate` and `Zlib.stream` are Rattle's, not ours. They, the compiler and the language may change with
the commit of Rattle that is used, and only the one below is tried.

## Many members

A gzip file may be many members, one after another, and the output is theirs together. The decoder reads them from start
to end. It has no random access and decodes no members in parallel. Files from tools that write many small members, such
as `bgzip`, need nothing special.

## Strictness

`Gunzip` refuses anything after the last member that isn't another member, zero padding included. It also refuses
reserved flags and a wrong header CRC. `gzip` itself is more lenient about padding.

`Unzlib` refuses a preset dictionary. Both refuse a checksum at its first wrong byte, where zlib waits for all of it.

## Building

It runs on x86-64 Linux, on a processor with AVX2 and BMI2 (x86-64-v3). That is Rattle's own requirement, the only
target its compiler has; nothing in this repository asks for more. There is no check for it: on an older processor a
program stops with an illegal instruction.

It needs a checkout of Rattle at `third_party/rattle`, whose compiler has been built with its `bootstrap.sh`. The proofs
use lemmas of its examples, so another commit may not do. This one was used:

    3237c1496bb7566637d2bacf51c67d8c984d4e56

The versions of everything else are in `.bazelversion` and `MODULE.bazel`. A build checks the proofs, and fails if one
doesn't hold:

    bazel build //symbols //zinflate //gunzip //unzlib //crc32 //adler32 //blocks //zdeflate //zencode

The tests compare `//unpack` with zlib, for each of `gzip`, `zlib` and `raw`, from a seed and for so many seconds. The
streams are zlib's own and ones that no compressor writes, whole or damaged, and cut into parts at random:

    bazel build //unpack
    python3 unpack/differential.py bazel-bin/unpack/unpack gzip 1 60

Those of `//pack` give random data to it, for any of the three formats, and gzip with a name, in parts of random sizes and with flushes, and zlib
has to give it back:

    bazel build //pack
    python3 pack/differential.py bazel-bin/pack/pack 1 60

All that the fixed codes can say is tried one by one:

    python3 unpack/fixed.py bazel-bin/unpack/unpack

And messages are sent down a pipe, to see that none is held back:

    python3 unpack/flush.py bazel-bin/unpack/unpack

GitHub runs all of this for each push (`.github/workflows/ci.yml`). Building the compiler takes too long there, so it takes
the compiler from a release of this repository, and checks its SHA-256. Its verdict relies on that file, which was built
from the commit above with `bootstrap.sh`. A second build of all its stages, on another machine, gave the same file, byte
for byte.

## Licence

Apache-2.0. See `LICENSE`. `symbols` is `examples/zlib/inflate` of Rattle, `blocks` is its `examples/zlib/blocks`, and the
files of `zdeflate` that say so are from its `examples/zlib/deflate`, copyright 2026 Anthropic PBC, under the same licence.
Changed files say that they are. Some files of `blocks` have parts from libdeflate, under the MIT licence in their headings, and from
zopfli, under Apache-2.0 (`blocks/src/third_party/zopfli/COPYING`). `zdeflate/src/planned.rt` has parts from zstd, under the
BSD licence in `zdeflate/third_party/zstd/LICENSE`.
