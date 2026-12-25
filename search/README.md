# A search for a better compressor

An experiment, and nothing here is proved or part of the library. The question was whether a machine search over an
encoder's heuristics finds one that is worth proving. **It didn't.** The encoder of Rattle's own example, which is proved, is
already within about 1% of what the format seems to allow.

## Where it starts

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

## What was tried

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

## How to run it

It needs `third_party/rattle`, as the [README](../README.md) says.

```sh
search/setup.sh DIR && cd DIR && bazel build //tool
python3 search/search.py DIR/bazel-bin/tool/tool TRAIN HELD 10 60
```

TRAIN and HELD are folders of files. Here they were up to 3 MiB each of source code, JSON, machine code, documentation, HTML
and a table for the search, and C headers, Python, bytecode, JavaScript, XML, POD, other JSON and other machine code for the
others. `encoder.patch` is what turns the example's constants into arguments. Every stream is checked with zlib.
