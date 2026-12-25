#!/bin/bash
# setup.sh DIR: makes a Bazel module in the new folder DIR, with a copy of the Rattle example's encoder whose
# heuristics are arguments. The copy isn't proved. Then `bazel build //tool` there builds it.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$here")
rattle=$root/third_party/rattle/rattle
mkdir "$1"
cd "$1"
cp -rL "$rattle/examples/zlib/blocks" "$rattle/examples/zlib/deflate" .
chmod -R u+w .
patch -s -p1 < "$here/encoder.patch"
sed "s#path = \"third_party/rattle/rattle\"#path = \"$rattle\"#" "$root/MODULE.bazel" > MODULE.bazel
cp "$root/.bazelrc" "$root/.bazelversion" .
if [ -e "$root/user.bazelrc" ]; then cp "$root/user.bazelrc" .; fi
touch BUILD.bazel
mkdir -p tool/src
cat > tool/BUILD.bazel <<'EOF'
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "tool",
    o3 = True,
    proved = False,
    whole_program = True,
    deps = [
        "//deflate",
        "@rattle//library/std",
    ],
)
EOF
cat > tool/src/main.rt <<'EOF'
//! `tool P0 … P24` writes a raw deflate stream for its input. search.py names the numbers.

use std::env;
use std::io::{self, Read, Write};

#[unconfined]
fn main() -> u8 {
    let mut arguments = env::args().skip(1);
    let mut p = [0u32; 32];
    for i in 0..25 {
        p[i] = arguments.next().unwrap().parse::<u32>().unwrap();
    }
    let mut data = Vec::new();
    io::stdin().read_to_end(&mut data).unwrap();
    let mut out = Vec::zeroed(data.len() + data.len() / 8 + 65536);
    let len = deflate::deflate(&data, 10, deflate::Kernels::None, &mut out, p);
    io::stdout().write_all(&out[..len]).unwrap();
    0
}
EOF
