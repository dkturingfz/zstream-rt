# Searches for a better compressor

Four experiments. The programs here aren't proved or part of the library.

- The first, below, looked for smaller output, and found nothing worth its cost.
- The second looked at size and speed together, for how each level looks for matches. **`//zdeflate` has what it found.**
- The third changed the algorithm of level 1, one idea after the other. **`//zdeflate` has the one that was best.**
- The fourth did the same for level 6, by size and speed, and found nothing that is better in both.

## Size and speed together

`levels.py` changes nine numbers for each level: how many bytes are hashed, how many links are followed, which matches are
taken without a plan, and where blocks may end. It keeps the settings that no other beats in both size and time. What it found
was then measured on the eight files below, and on twelve more that nothing here had seen before: C++, Rust, TypeScript,
Perl, CSS, SVG, CSV, Markdown, translations, fonts, shared libraries and other data. The new setting next to the old one:

| Level | What changed | Size, eight files | Time | Size, twelve files | Time |
| --- | --- | ---: | ---: | ---: | ---: |
| 6 | Hashes 4 bytes in place of 5 | −0.5% | −1% | −0.3% | 0% |
| 7 | The same | −0.5% | −2% | −0.4% | −2% |
| 10 | Hashes 4 and 3 bytes everywhere, 24 links in place of 64 | −0.2% | −7% | −0.2% | −5% |

A mean hides some: the worst file is 0.3% larger, and at level 10 four files of text take 7% to 17% longer. Levels 8 and 9
stay. No setting was much faster than level 6. So level 1 has another algorithm, `zdeflate/src/fast.rt`, which isn't from here.

A verdict on a new setting takes seconds, since the contracts say nothing of these numbers. So all that a search can break is
size and speed, and these it measures. It runs on a copy of the module in which `levels.patch` is applied to `zdeflate` and
`bench/encode`, with `proved = False` for both:

```sh
python3 search/levels.py bazel-bin/bench/encode/encode TRAIN HELD 60
```

## The algorithm of level 1

Here no program searches. Each idea is written by hand into a copy without proofs and timed in turns with the old one. The
rules were set before: 24 files to choose by, and then one measurement on files of 16 other kinds. An idea had to give 2%
fewer bytes in no more time, or take 5% less time for no more bytes, with no file more than 2% larger or 5% slower.
[`fast.txt`](fast.txt) has the settings that were tried. This is what each idea did by itself:

| Idea | Size | Time |
| --- | ---: | ---: |
| **Note five places inside a match, in place of one** | −3.6% | −3% |
| Extend a match to the left | −2.1% | +4% |
| Look one place further before taking a match | −3.9% | +9% |
| Two places for each hash | −2.7% | +27% |
| Look at two places at once | −1.4% | +1% |
| Try the last distance first | −0.8% | +3% |
| Keep 16 more bits of the hash, to look at fewer places | −0.1% | +12% |
| A table of half the size | +1.7% | −7% |
| One of twice the size | −1.1% | +9% |
| Hash 6 bytes | +0.6% | −1% |
| Hash 4 bytes | +1.8% | +2% |

The first was chosen. It gives longer matches, so there are fewer tokens, which saves more time than the notes take. On the
16 files it gave −2.2% and −1.9%, but one file was 2.3% larger, so by the rules **it failed**. The copy noted later places
first, and so an earlier place with the same hash replaced them. The version for the library notes them in order. It got
another 16 files, of kinds not used before, with the same rules: **−2.8% and −2.6%**, no file larger, and none more than 1.1%
slower. Its proof is one contract of two lines.

### More rounds

Four more started from there, with all files seen so far to choose by. First they looked at where it was still slower than
level 1 of zlib-rs: on 17 of 58 files, nearly all of them text that compresses to 15% to 25%.

| Round | Idea | Size | Time |
| --- | --- | ---: | ---: |
| 2 | Write up to two literals without a jump, since two of three matches have none before them | 0% | −1% |
| 2 | Compare 64 bytes before the loop for long matches | 0% | −1% |
| 3 | **One jump for whether an earlier place is valid and has the same bytes, in place of three** | 0% | −8% |
| 3 | **Blocks may end every 2048 tokens, not 1024** | +0.2% | −4% |
| 3 | Leave out short matches that are far away | +0.2% | +8% |
| 3 | Look one place further, with the one jump | −1.8% | +10% |
| 4, 5 | **A table of twice the size, with both of the above** | −0.9% | −8% |
| 5 | Extend to the left as well | −1.8% | −6% |

The second round found nothing, and what it assumed was wrong: the jump for literals isn't what takes the time. Without the
third jump a larger table pays off, which in the first round took 9% longer. The three in bold went into the library. On 27
files that hadn't been used, measured once: **−0.8% and −10.2%**, each of them faster, and none more than 0.1% larger. The
larger table costs a stream of less than 1 KB 0.3 microseconds, 7% of its time. The proofs needed no change.

### Until nothing more came

Then a program went on by itself from the new version, with 83 files. In each round it made 14 variants with one or two
changes to the best so far, of 14 kinds, and measured the best three again. It stopped after 27 rounds, when six in a row had
found nothing. By round 13 it had all it would get: 11% to 12% less time for the same bytes. The rest was noise.

Most of that came from hashing 6 bytes, which the means didn't show to be bad: machine code got 4.9% larger. Without it three
changes were left: blocks of up to 4096 tokens, a note at every 16th place of long matches, and one bound for the loop. They
gave −0.6% and −4.3% on the 83 files. As a proved version, on 24 files that hadn't been used, it was +0.1% and −2.6%, and the
rule asked for 3%. **So it was left out**, and level 1 is as the rounds before made it.

The bests of rounds 9 to 13, as the search had them, were also tried on those 24 files, and on 11 programs that hadn't been
used. They are a trade and no gain: 7% to 10% less time for 0.9% to 1.5% more bytes, and 3.6% to 4.2% more on programs. A font
got 7% larger. On the 83 files that they were chosen by, the bytes had seemed the same.

## The algorithm of level 6

This copy takes 24 numbers when it runs, and variants of the loop that plans. 120 files were cut into two halves, one to search
on and one to check with. The score counted the worst file as well as the means. To go into the library, a version had to be no
worse in size and time, and 1% smaller or 3% faster.

A program changed the numbers for 20 rounds, until six in a row had found nothing. Then came changes by hand. **Nothing met the
rule.** Each gain in size costs time, and the other way round:

| Idea | Size | Time |
| --- | ---: | ---: |
| Follow one more link from a match of 8 bytes or more | −0.5% | +3.5% |
| The same, only while the match is shorter than 32 | −0.5% | +3% |
| Weigh the match of the nearest link too, when a longer one is held | −0.4% | +8% |
| Weigh lengths two shorter too | −0.1% | +4% |
| Weigh only the full length | +0.3% | −4% |
| Only the full length, and one more link | −0.2% | 0% |
| Try more codes for each block | −0.1% | +3% |
| Blocks may end every 2048 tokens | +0.1% | −1% |
| Plan parts of 8192 bytes | 0% | −2% to 0% |
| Plan parts of 2048 bytes | +0.2% | +3% |
| Correct the prices of literals by the bytes to come | +0.3% | +13% |
| Plan the first part twice | 0% | 0% |

The first is the best bargain. On 19 files that nothing had seen it gave −0.4% and +3.7%, and level 7 −0.8% and +10.2%. That is
a trade and no gain, so level 6 stays as it is. [`planned.txt`](planned.txt) has all settings.

## Size alone

This was on the encoder of Rattle's own example, before `//zdeflate`. The question was whether a machine search over its
heuristics finds one that is worth proving. **It didn't.** The encoder of Rattle's own example, which is proved, is
already within about 1% of what the format seems to allow.

### Where it starts

Sizes and CPU times against zlib 1.3 at level 6, as geometric means over eight files that the search never saw:

| Encoder | Size | Time |
| --- | ---: | ---: |
| zlib 9 | −1.0% | 2.54 |
| libdeflate 9 | −1.4% | 1.01 |
| libdeflate 12 | −4.7% | 8.77 |
| Rattle's example, level 8 | −3.3% | 0.42 |
| Rattle's example, level 10 | −4.2% | 0.83 |

The bar was 3% smaller than zlib 6 in the same time. The example passes it as it is, so it became what to beat. On the first
512 KiB of the same files zopfli, which is far slower, gets 0.4% to 1.5% below level 10.

### What was tried

Hill climbing over 13 numbers that cost no time: the prices and their bounds, how fast they forget, and where blocks end.
The two runs tried 1342 settings.

| | Six files of the search | Eight others |
| --- | ---: | ---: |
| Level 8 | −6.59% → −6.94% | −3.27% → −3.34% |
| Level 10 | −7.58% → −7.70% | −4.17% → −4.32% |

Most of what level 8 gained was fitted to the files of the search, and two of the eight others got larger. On the others
level 10 took 0.79 of zlib's time instead of 0.72, though the times are noisy.

Two changes of the algorithm: to plan each part twice, the second time with the counts of the first plan, and to try every
length of a match. With both, and the numbers found above, the others get to −4.47%, in 2.4 times the time of level 10.

So what is left is 0.1% to 0.3%. That isn't worth a changed encoder.

### How to run it

It needs `third_party/rattle`, as the [README](../README.md) says.

```sh
search/setup.sh DIR && cd DIR && bazel build //tool
python3 search/search.py DIR/bazel-bin/tool/tool TRAIN HELD 10 60
```

TRAIN and HELD are folders of files. Here they were up to 3 MiB each of source code, JSON, machine code, documentation, HTML
and a table for the search, and C headers, Python, bytecode, JavaScript, XML, POD, other JSON and other machine code for the
others. `encoder.patch` is what turns the example's constants into arguments. Every stream is checked with zlib.
