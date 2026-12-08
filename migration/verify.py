#!/usr/bin/env python3
"""Verify the extraction offline. An optional full NovaOS repository checks the source side."""
import hashlib
import json
from pathlib import Path
import sys
import tomllib

from compare import OS, FS, git, require, rev, sha

HERE = Path(__file__).resolve().parent
REPO = HERE.parent


def load(name):
    return json.loads((HERE/(name+".json")).read_text())


def tree(repo, spec):
    files = {}
    for row in git(repo, "ls-tree", "-rz", spec).split(b"\0"):
        if row:
            info, path = row.split(b"\t", 1)
            mode, kind, oid = info.decode().split()
            require(kind == "blob", path)
            files[path.decode()] = mode, oid
    return files


def metadata(repo, oid):
    header, body = git(repo, "cat-file", "commit", oid).split(b"\n\n", 1)
    return [s for s in header.splitlines() if s.startswith((b"author ", b"committer ", b"encoding "))], body


def verify(repo, source=None):
    lock, manifest, history = load("dependencies"), load("inventory"), load("history")
    require((lock["os"], lock["engine"], history["source"], history["tip"]) == (OS, FS, OS, FS), "pins")
    require(rev(repo, FS+"^{tree}") == lock["tree"], "engine tree")
    require(tree(repo, FS) == {p: (r["mode"], r["blob"]) for p, r in manifest.items()}, "inventory")
    for path, entry in manifest.items():
        p = repo/path
        require(not p.is_symlink() and p.is_file() and p.resolve() == p, path)
        require(bool(p.stat().st_mode & 0o111) == (entry["mode"] == "100755"), path)
        data = p.read_bytes()
        oid = hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
        require(oid == entry["blob"] and len(data) == entry["bytes"] and
                hashlib.sha256(data).hexdigest() == entry["sha256"], path)
    # Reject extra inputs, including untracked Rust modules or Cargo configuration.
    for p in repo.rglob("*"):
        rel = p.relative_to(repo)
        if rel.parts[0] in (".git", ".github", "migration"):
            continue
        require(not p.is_symlink() and (p.is_dir() or str(rel) in manifest), str(rel))
    checks = {}
    for file in sorted(repo.glob("docs/transactions-natives/t*/evidence/SHA256SUMS")):
        for line in file.read_text().splitlines():
            digest, path = line.split(maxsplit=1)
            p = file.parent/path.lstrip("*")
            rel = str(p.relative_to(repo))
            require(rel in manifest and rel not in checks and sha(p) == digest, rel)
            checks[rel] = digest
    require(checks == load("evidence") and len(checks) == 39, "historical checksums")
    records = history["revisions"]
    projected = {k: v for k, v in records.items() if v["reason"] == "projected"}
    reachable = set(git(repo, "rev-list", FS).decode().split())
    require(len(projected) == len(reachable) == 48 and
            {v["target"] for v in projected.values()} == reachable, "history coverage")
    for old, row in projected.items():
        require(rev(repo, row["target"]+"^{tree}") == row["tree"], old)
    for old, row in records.items():
        require((row["target"] is None and row["tree"] is None and row["reason"] == "outside") or
                (row["target"] in reachable and row["reason"] in ("unchanged", "projected")), old)
    if source:
        require(rev(source, OS+":novaFS") == lock["tree"], "source tree")
        require(set(git(source, "rev-list", OS).decode().split()) == set(records), "source graph")
        for path, oid in lock["os_git_objects"].items():
            require(rev(source, OS+":"+path) == oid, path)
        calls = tomllib.loads(git(source, "show", OS+":novaOS/abi/syscalls.toml").decode())["call"]
        require(len(calls) == 48, "selector count")
        for path in lock["unchanged_since_T6"]:
            require(rev(source, lock["baseline"]+":"+path) == lock["os_git_objects"][path], path)
        for old, row in projected.items():
            require(metadata(source, old) == metadata(repo, row["target"]), old)
    print("OK", FS, len(manifest), "files,", len(projected), "projected commits,",
          len(checks), "historical checksums, source comparison", bool(source))


if __name__ == "__main__":
    if len(sys.argv) > 2:
        raise SystemExit("verify.py [FULL_NOVAOS_REPOSITORY]")
    verify(REPO, Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else None)
