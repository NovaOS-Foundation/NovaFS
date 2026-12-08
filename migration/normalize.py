#!/usr/bin/env python3
"""Compare default bare engine libraries at distinct checkout paths, offline."""
import filecmp
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import time

from compare import OS, FS, NATIVE, environment, export, record, require, sha
from verify import verify


def compare(source, first, second, out):
    verify(first, source)
    verify(second, source)
    require(first != second and not out.exists() and
            not any(out.is_relative_to(p) for p in (source, first, second)), "Use fresh external scratch")
    require(shutil.disk_usage(out.parent).free > 42*2**30, "Insufficient reserve")
    out.mkdir(mode=0o700)
    (out/"tmp").mkdir()
    export(source, out/"original", OS, "novaFS")
    start = time.monotonic()
    report = dict(source=OS, engine=FS, targets={})
    env = environment(out)
    cache = Path(env.get("CARGO_HOME", Path.home()/".cargo")).resolve()
    for isa in NATIVE:
        files = []
        for label, src in [("original", out/"original/novaFS"), ("first", first), ("second", second)]:
            require(shutil.disk_usage(out).free > 34*2**30, "Insufficient reserve")
            target = out/label/"target"
            # Additional arguments reach only the engine. Cargo still applies the
            # target-specific software backends from the unmodified workspace.
            sp.run(["rustup", "run", "stable", "cargo", "rustc", "--locked", "--offline",
                    "--release", "--lib", "--target", isa, "--",
                    "--remap-path-prefix", str(src)+"=/src/novafs",
                    "--remap-path-prefix", str(cache)+"=/cargo"],
                   cwd=src, env=dict(env, CARGO_TARGET_DIR=str(target)), check=True)
            lib = target/isa/"release/libnovafs.rlib"
            require(os.fsencode(src) not in lib.read_bytes(), "Embedded checkout path")
            files.append(lib)
        require(all(filecmp.cmp(files[0], f, shallow=False) for f in files[1:]), isa+" differs")
        report["targets"][isa] = dict(sha256=sha(files[0]), bytes=files[0].stat().st_size,
                                     equal=["original", "first", "second"])
    report["seconds"] = round(time.monotonic()-start, 3)
    record(out/"normalized.json", report)
    print(report)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit("normalize.py NOVAOS_REPOSITORY FIRST_NOVAFS SECOND_NOVAFS NEW_SCRATCH")
    compare(*(Path(x).resolve() for x in sys.argv[1:]))
