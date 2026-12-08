#!/usr/bin/env python3
"""Stage historical NovaOS imports in a fresh directory, without changing either checkout."""
from pathlib import Path
import shutil
import subprocess as sp
import sys
import time

from compare import OS, FS, HOST, environment, export, record, require, rev, sha

IMPORTS = ["novaOS/abi/file_tx.rs", "novaOS/user/novafs/transactions.rs",
           "novaOS/user/novafs/transactions/operations.rs", "novaOS/user/novafs/files/tmp_store.rs"]


def stage(os_repo, fs_repo, out):
    require(not out.exists() and not any(out.is_relative_to(p) for p in (os_repo, fs_repo)),
            "Use a fresh directory outside both repositories")
    require(shutil.disk_usage(out.parent).free > 42*2**30, "Insufficient reserve")
    require(rev(os_repo, OS+":novaFS") == rev(fs_repo, FS+"^{tree}"), "Unexpected source")
    from verify import verify
    verify(fs_repo, os_repo)
    out.mkdir(mode=0o700)
    (out/"tmp").mkdir()
    export(os_repo, out, OS, *IMPORTS)
    export(fs_repo, out/"novaFS", FS, ".")
    result = dict(os=OS, engine=FS, imports={p: sha(out/p) for p in IMPORTS}, compiled=[])
    start = time.monotonic()
    for isa in HOST:
        env = dict(environment(out), NOVAFS_TARGET=isa)
        for cwd, flags in [(fs_repo, ["test", "--tests", "--no-run"]),
                           (out/"novaFS", ["test", "--all-features", "--no-run"]),
                           (out/"novaFS", ["build", "--examples", "--all-features"])]:
            require(shutil.disk_usage(out).free > 34*2**30, "Insufficient reserve")
            profile = "standalone" if cwd == fs_repo else "assembled"
            env["CARGO_TARGET_DIR"] = str(out/profile)
            sp.run([cwd/"lab/run", *flags, "--offline"], cwd=cwd, env=env, check=True)
            result["compiled"].append([isa, profile, *flags])
    result["seconds"] = round(time.monotonic()-start, 3)
    record(out/"compiled.json", result)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("stage.py NOVAOS_REPOSITORY NOVAFS_REPOSITORY NEW_SCRATCH")
    stage(*(Path(x).resolve() for x in sys.argv[1:]))
