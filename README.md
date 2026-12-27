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
| `//members` | Compresses gzip on several threads, as members that make one file. |
| `//files` | Decodes or compresses a whole gzip file, from one descriptor to another. The compressor takes several threads. |

`//unpack` and `//pack` are programs for tests and trials. Their own loops have no contract, but those of `//files` do.
[`examples/zcat`](examples/zcat) shows how to use the libraries from another module.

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
| 1 | 17.9% larger | 10.7 times | 14.8% larger | 4.6 times |
| 6 | 0.7% smaller | 4.9 times | 3.2% smaller | 2.1 times |
| 8 | 3.1% smaller | 3.2 times | 5.6% smaller | 1.4 times |
| 10 | 4.2% smaller | 1.8 times | 6.6% smaller | 0.75 times |

Next to level 1 of zlib-rs, level 1 is 20% smaller and 1.3 times as fast. That is a mean: on some text that compresses well
it is up to 6% slower. At level 6 it is faster than zlib-rs at any level but 1. On small inputs, from 20 bytes on, it is no
slower than zlib-rs at level 6. On data that repeats itself throughout it has 0.6 to 0.8 of the speed, for fewer bytes.
[`bench`](bench/README.md) has it all. `//pack` takes 1.3 MiB
of memory at level 1, 1.6 MiB at level 6 and 2.1 MiB at level 10, all in all.

## Whole files, and several threads

`//files` reads and writes for you. `gunzip(input, output)` and `gzip(input, output, level, threads)` take two of Linux's
file descriptors, and go on until the input ends. Their contracts, in `files/specs/Lib.antt`, are about the system calls:

- They make no calls but reads of `input` and writes of `output`.
- If `gunzip` returns `Done`, it has read up to the end, and written just what the reference gives for that. At any time
  before, the output is the start of what the file decodes to, if it turns out to be valid. `Invalid` means that
  the file isn't, or that no file with this start is.
- If `gzip` returns `true`, it has read up to the end, and the reference decodes what it wrote to what it read.
- `Failed`, or `false`, means that the last call gave an error, or was a write that took nothing. A read that a signal
  cut short is tried again.

`//members` is what `gzip` runs on several threads: `compress(input, level, threads)` cuts the input into four parts
of the same length for each thread, at least 128 KiB each, and gives one gzip member for each part. A thread that is
done with a part takes the next one that is left. By its contract the reference decodes them together to the input,
and goes on with whatever follows them. So the results for many pieces are one gzip file, as `append` in its `specs`
says.

This is `gzip` of `//files` on 68 MB of mixed files, from a file to a file, on 4 processors, median of 9 runs:

| Level | Threads | MB/s | Size |
| --- | ---: | ---: | ---: |
| 1 | 1 | 353 | 31.3% |
| 1 | 2 | 536 | 31.4% |
| 1 | 4 | 770 | 31.4% |
| 6 | 1 | 176 | 27.2% |
| 6 | 2 | 297 | 27.3% |
| 6 | 4 | 479 | 27.3% |

This machine doesn't get to four times the speed in any way: at level 6, four programs at once, with one thread each, get to
713 MB/s together.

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
| The Rattle code of all eleven libraries meets its contracts, and ends. `//files` isn't proved to end, since it waits for its input | Proved: `bazel build` accepts it |
| Where a DEFLATE stream ends, and what it gives, doesn't depend on what comes after it | Proved, of the reference and the model |
| After a `Mismatch`, another checksum and length would have made the input valid | Proved: it is in the contract of `feed` |
| The program `//unpack`, against zlib | Tried on random streams with `unpack/differential.py`, and on all of the fixed codes with `unpack/fixed.py` |
| The program `//pack`, and `gzip` of `//files` on several threads, against zlib | Tried on random data with `pack/differential.py` |
| Several threads together write gzip that decodes to their input | Proved: it is in the contract of `//members` |
| `//files`, from its reads to its writes | Proved: it is in its contracts |
| A flushed message has been handed out in full when `feed` returns `NeedInput` | Proved, from the contracts |
| Messages that zlib has flushed come out of `//unpack` at once | Tried with `unpack/flush.py` |
| The program `examples/zcat`, from its reads to its writes | Proved, and tried with its `check.py` |

## Using it from your own module

Put this in your `MODULE.bazel`, with the path of your own checkout of Rattle, its compiler built
([Building](#building) says which commit):

    bazel_dep(name = "zstream", version = "0.3.0")
    git_override(
        module_name = "zstream",
        commit = "bc7179e531389a80b60001a9ca89521b3cf1d89a",  # v0.3.0
        remote = "https://github.com/dkturingfz/zstream-rt.git",
    )

    bazel_dep(name = "rattle")
    local_path_override(
        module_name = "rattle",
        path = "../rattle/rattle",
    )

Then `@zstream//gunzip`, and the other libraries, can stand in the `deps` of a `rattle_library` or `rattle_binary`. Your
first build checks their proofs too. That takes about 10 minutes on 4 processors, and most of it is for the proofs of Rattle's
own `core` and `std`. With Bazel's `--disk_cache=PATH`, for instance in a `.bazelrc`, your other modules can
share the results.

[`examples/zcat`](examples/zcat) is a Bazel module of its own. It uses only what `//files` gives to everyone, and has all
that you need:

- `MODULE.bazel` is as above, but takes zstream from this checkout. Your module has to say where Rattle is, since
  zstream's own `local_path_override` counts only when zstream is the main module. Take the version in `.bazelversion`.
- `src/main.rt` calls `files::gunzip`.
- `specs/Lib.antt` says what that means for the program's system calls. If it exits with 0, it has read the whole input and
  written just what `gunzip`, the reference, gives for it. At any time before, the output is a
  prefix of what the file decodes to, if it turns out to be valid.
- `proofs` are about 30 lines, since the loop is in `//files`. To read or write something else than a descriptor, write
  a loop of your own with `//gunzip`, as in `files/src/lib.rt`: it calls `feed` until that returns `NeedInput`, and writes each
  part. `Goes` in `files/specs/Lib.antt` is what the loop keeps, and `files/proofs/Calls.antt` has the steps.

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
| `//members` | `compress` | `Compresses`, `joined`, and the proofs `decodes`, `append`, `joined_with` |
| `//files` | `gunzip`, `gzip`. `Ending` | `Since`, `Decoding`, `Ends` with `Decoded`, `HasFailed` and `Refused`, `Moving`, `Closes` with `Encoded` |

The names in contracts are those of each library's `specs`. Those of flushing, since version 0.1.1, are `Flushed`, `Arrives`
and `Follows`, and the proofs of the last two, `arrives` and `follows`. A contract may promise more in a later version, but not less.
What the functions accept and refuse is part of this too, as [Strictness](#strictness) has it.

`//members` and `//files` will be public from the next version on, which isn't out yet. How they cut the input into members isn't
promised.

Version 0.3.0 makes `//zencode` public. The other public libraries are as in 0.2.0. An `Encoder` accepts any
`level`, and that stays so. What isn't promised is what a level does, how long the output is below the bound, and that the same
input gives the same bytes in another version.

Version 0.2.0 has a new `Mismatch` in the `Status` of `//gunzip` and `//unzlib`, for what was `Invalid` before, and
`//unzlib` has a `Status` and a `Progress` of its own in place of `//zinflate`'s. So a `match` on these needs a new arm, and
code that names the types for `//unzlib` has to take them from there. What is accepted and what is decoded are the same.

All else may change at any time, even where the language lets you name it:

- `//zdeflate`, `//symbols` and `//blocks`, which are there for the other libraries, and the other fields of `Wrapped`
- The programs `//unpack`, `//pack`, `//pack/threads`, `//bench/rattle` and `//bench/encode`
- `State` and `Mode` of `//gunzip` and `//unzlib`, and all other `specs` and `proofs`. `Drains` rests on some of these:
  that no output is held back stays, but not how it is put.
- Speed, and how much memory is used

The references `inflate` and `Zlib.stream` are Rattle's, not ours. They, the compiler and the language may change with
the commit of Rattle that is used, and only the one below is tried.

## Many members

A gzip file may be many members, one after another, and the output is theirs together. The decoder reads them from start
to end. It has no random access and decodes no members in parallel, those of `//members` included. Files from
tools that write many small members, such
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

    bazel build //symbols //zinflate //gunzip //unzlib //crc32 //adler32 //blocks //zdeflate //zencode //members //files

The tests compare `//unpack` with zlib, for each of `gzip`, `zlib` and `raw`, from a seed and for so many seconds. The
streams are zlib's own and ones that no compressor writes, whole or damaged, and cut into parts at random:

    bazel build //unpack
    python3 unpack/differential.py bazel-bin/unpack/unpack gzip 1 60

Those of `//pack` give random data to it, for any of the three formats, and gzip with a name, in parts of random sizes and
with flushes, or to `//files` on several threads, and zlib has to give it back:

    bazel build //pack //pack/threads
    python3 pack/differential.py bazel-bin/pack/pack 1 60 bazel-bin/pack/threads/threads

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
