#!/usr/bin/env python3
"""Exercise the moved workspace, both Darwin ABIs and the projected historical writer."""
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess as sp
import sys
import tempfile
import time

from compare import FS, HOST, NATIVE, environment, export, record, require, rev, sha

P8 = "8cb656c771884a11ac69729eefa0fd3d79ba2998"
TESTS = [
    ("p9_temps", "horloge_profils_et_cycles"),
    ("p9_migration", "historiques_publics_et_temoin"),
    ("p9_pannes", "transaction_p9_interrompue_dates_renommage_snapshot_et_clone"),
    ("p7_secure", "clones_compression_export_restauration_et_divergence_de_deux_images"),
    ("p8_scrub", "reconstruction_du_certificat_et_remontage"),
    ("durability", "p1_crash_at_each_protocol_boundary"),
    ("transactions_t5", "admission_is_all_or_nothing_and_cannot_spend_the_unlink_reserve"),
]


def check(repo, out):
    require(__debug__, "Keep Python assertions enabled")
    require(not out.exists() and not out.is_relative_to(repo), "Use a fresh external directory")
    require(shutil.disk_usage(out.parent).free > 42*2**30, "Insufficient reserve")
    require(rev(repo, FS+"^{tree}") == "0abbc21df1c355a1b0fc1c17198bd59eab0a7587", "Wrong source history")
    require(rev(repo, P8+"^{tree}") == "0e2e793692f31d23423405dff623f08b29ec4513", "Wrong historical tree")
    from verify import verify
    verify(repo)
    out.mkdir(mode=0o700)
    (out/"tmp").mkdir()
    env = environment(out)
    os.environ.update(env)
    start = time.monotonic()
    report = dict(source=FS, historical=P8, tests=[], exchange=[], portable={}, binaries={})
    export(repo, out/"p8", P8, ".")
    for isa in NATIVE:
        sp.run(["rustup", "run", "stable", "cargo", "build", "--release", "--lib",
                "--locked", "--offline", "--target", isa], cwd=repo, env=env, check=True)
        report["portable"][isa] = sha(out/"target"/isa/"release/libnovafs.rlib")
    for isa in HOST:
        e = dict(env, NOVAFS_TARGET=isa)
        for suite, name in TESTS:
            extra = ["--features", "experimental-transactions"] if suite == "transactions_t5" else []
            text = sp.check_output([repo/"lab/run", "test", "--offline", "--test", suite,
                                    *extra, "--", "--exact", name], cwd=repo, env=e, text=True)
            require(re.search(r"test result: ok\. 1 passed; 0 failed;", text), text)
            print(isa, suite, name, flush=True)
            report["tests"].append([isa, suite, name, "passed"])
        for src, target in [(repo, out/"target"), (out/"p8", out/"old-target")]:
            sp.run([src/"lab/run", "build", "--offline", "--bin", "novafs"], cwd=src,
                   env=dict(e, CARGO_TARGET_DIR=str(target)), check=True)
            report["binaries"][isa+"/"+target.name] = sha(target/isa/"release/novafs")
    scenario = runpy.run_path(str(repo/"lab/p9-interop.py"))["scenario"]
    for writer, reader in (HOST, HOST[::-1]):
        for sector in (512, 4096):
            with tempfile.TemporaryDirectory(dir=out/"tmp") as tmp:
                result = scenario(Path(tmp), out/"target"/writer/"release/novafs",
                                  out/"target"/reader/"release/novafs",
                                  out/"old-target"/writer/"release/novafs",
                                  out/"old-target"/reader/"release/novafs", sector)
                report["exchange"].append(result)
                print(result, flush=True)
    report["seconds"] = round(time.monotonic()-start, 3)
    record(out/"checks.json", report)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("check.py NOVAFS_REPOSITORY NEW_SCRATCH")
    check(*(Path(x).resolve() for x in sys.argv[1:]))
