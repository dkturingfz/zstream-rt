# Searches for a better compressor

Two experiments. The programs here aren't proved or part of the library.

- The first, below, looked for smaller output, and found nothing worth its cost.
- The second looked at size and speed together, for how each level looks for matches. **`//zdeflate` has what it found.**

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
