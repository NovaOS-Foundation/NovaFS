#!/usr/bin/env python3
"""Compare offline builds in a new private scratch directory on Darwin."""
import filecmp
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess as sp
import sys
import tarfile
import time

OS = "84d18d6eaf5a2ae09e5d24386d99ca98ceda0f76"
FS = "f38b6404a2b0a7b14dabf732706744b76b408ebc"
HOST = ["aarch64-apple-darwin", "x86_64-apple-darwin"]
NATIVE = ["aarch64-unknown-none-softfloat", "x86_64-unknown-none"]
ADAPTER = ["novaOS/.cargo", "novaOS/abi", "novaOS/user", "novaOS/kernel/build.rs"]


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def git(repo, *args):
    return sp.check_output(["git", "-C", repo, *args], env=dict(
        os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1"))


def rev(repo, spec):
    return git(repo, "rev-parse", "--verify", spec).decode().strip()


def export(repo, target, revision, *paths):
    target.mkdir(parents=True, exist_ok=True)
    data = git(repo, "archive", "--format=tar", revision, "--", *paths)
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        archive.extractall(target, filter="data")


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def record(p, value):
    with p.open("x") as f:
        json.dump(value, f, sort_keys=True, indent=2)
        f.write("\n")


def environment(root):
    env = dict(os.environ)
    for k in ("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS", "RUSTC_WRAPPER", "RUSTC_WORKSPACE_WRAPPER"):
        env.pop(k, None)
    env.update(CARGO_NET_OFFLINE="true", CARGO_INCREMENTAL="0", CARGO_TARGET_DIR=str(root/"target"),
               TMPDIR=str(root/"tmp"), PYTHONDONTWRITEBYTECODE="1")
    for tool in ("rustc", "rustdoc"):
        env[tool.upper()] = sp.check_output(["rustup", "which", "--toolchain", "stable", tool], text=True).strip()
    return env


def service_flags(service):
    return "\x1f".join(["-Crelocation-model=static", "-Cno-redzone=yes",
                        "--cfg", 'sha2_backend="soft"', "--cfg", 'chacha20_backend="soft"',
                        "--cfg", 'poly1305_backend="soft"', "-Clink-arg=-zmax-page-size=4096",
                        "-Clink-arg=-T" + str(service/"service.ld")])


def build(source, extracted, out, which):
    # Both builds use the very same absolute paths, each with a fresh target.
    root = out/"stage"
    root.mkdir()
    (root/"tmp").mkdir()
    export(source, root, OS, *ADAPTER)
    engine = root/"novaFS"
    if which == "original":
        export(source, root, OS, "novaFS")
    else:
        export(extracted, engine, FS, ".")
    service = root/"novaOS/user/novafs"
    env = environment(root)
    results = {}
    graphs = {}
    for isa in HOST + NATIVE:
        jobs = [(engine, "host", ["--bins"])] if isa in HOST else [
            (engine, "portable", ["--lib", "--all-features"]),
            (service, "service", []),
            (service, "transactions-t3", ["--features", "transactions-t3"])]
        for cwd, profile, opts in jobs:
            require(shutil.disk_usage(out).free > 34*2**30, "Insufficient reserve")
            key = isa + "/" + profile
            target = root/"target"/profile
            e = dict(env, CARGO_TARGET_DIR=str(target))
            if cwd == service:
                e["CARGO_ENCODED_RUSTFLAGS"] = service_flags(service)
            cargo = ["rustup", "run", "stable", "cargo"]
            flags = ["--locked", "--offline", "--target", isa]
            features = [arg for arg in opts if arg not in ("--lib", "--bins")]
            graph = sp.check_output(cargo + ["tree", "-e", "normal,build,features"] + flags + features,
                                    cwd=cwd, env=e, text=True)
            graphs[key] = graph.replace(str(root), "$ASSEMBLY")
            print(which, key, flush=True)
            sp.run(cargo + ["build", "--release"] + flags + opts, cwd=cwd, env=e, check=True)
            names = {"host": ["novafs", "novafs-bench"], "portable": ["libnovafs.rlib"]}.get(profile, ["novaos-storage"])
            for name in names:
                p = target/isa/"release"/name
                results[key+"/"+name] = dict(bytes=p.stat().st_size, sha256=sha(p))
    record(root/"binaries.json", results)
    record(root/"graphs.json", graphs)
    root.rename(out/which)
    return results, graphs


def main(source, extracted, out):
    require(not out.exists() and not out.is_symlink(), "Use a fresh destination")
    require(not any(out.is_relative_to(p) for p in (source, extracted)), "Build outside repositories")
    require(shutil.disk_usage(out.parent).free > 42*2**30, "Insufficient reserve")
    require(rev(source, OS+":novaFS") == rev(extracted, FS+"^{tree}"), "Source tree mismatch")
    out.mkdir(mode=0o700)
    start = time.monotonic()
    a, ga = build(source, extracted, out, "original")
    b, gb = build(source, extracted, out, "extracted")
    differences = [n for n in a if b.get(n) != a[n]]
    for key in a:
        isa, profile, name = key.split("/")
        rel = Path("target")/profile/isa/"release"/name
        if key not in differences and not filecmp.cmp(out/"original"/rel, out/"extracted"/rel, shallow=False):
            differences.append(key)
    record(out/"comparison.json", dict(source=OS, extracted=FS, tree=rev(source, OS+":novaFS"),
           system=platform.mac_ver()[0], machine=platform.machine(),
           rust=sp.check_output(["rustup", "run", "stable", "rustc", "-vV"], text=True),
           cargo=sp.check_output(["rustup", "run", "stable", "cargo", "-V"], text=True).strip(),
           seconds=round(time.monotonic()-start, 3), binaries=a, differences=differences, graphs_equal=ga==gb))
    require(not differences and ga == gb, "See comparison.json and both build directories")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("compare.py NOVAOS_REPOSITORY NOVAFS_REPOSITORY NEW_SCRATCH")
    main(*(Path(x).resolve() for x in sys.argv[1:]))
