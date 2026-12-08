#!/usr/bin/env python3
"""Reproduce the NovaFS source projection in a new local repository, offline."""
import json, os, pathlib, subprocess, sys

BASE = "84d18d6eaf5a2ae09e5d24386d99ca98ceda0f76"
MOVE = "d0ba7cb3a6c8686be4b8a334ca9d087e1c173750"
PREFIX = b"prototype/novafs/"
P = pathlib.Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def project(src, dst, output):
    for key in list(os.environ):
        if key.startswith("GIT_"):
            del os.environ[key]
    os.environ.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1",
                      GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    require(not dst.exists() and not output.exists(), "Use new paths")
    require(not dst.is_relative_to(src) and not output.is_relative_to(src), "Keep the source untouched")

    def git(repo, *args, data=None):
        return subprocess.check_output(["git", "-c", "core.hooksPath=" + os.devnull, "-c", "gc.auto=0",
                                        "-C", repo, *args], input=data)

    def lines(repo, *args):
        return git(repo, *args).decode().splitlines()

    require(lines(src, "rev-parse", "--is-shallow-repository") == ["false"], "Full source required")
    graph = lines(src, "rev-list", "--topo-order", "--reverse", "--parents", BASE)
    require(MOVE in {r.split()[0] for r in graph}, "Missing path transition")
    moved = {p.encode() for p in lines(src, "diff", "--diff-filter=D", "--no-renames",
                                     "--name-only", MOVE + "^", MOVE, "--", "docs")}
    require(len(moved) == 17, "Unexpected historical documentation")
    dst.mkdir(mode=0o700)
    git(dst, "init", "--quiet", "--initial-branch=main", "--template=")
    objects, roots, newer, trees = set(), set(), set(), {}

    def early_tree(entries):
        rows = []
        sub = {}
        for path, spec in entries.items():
            first, sep, tail = path.partition(b"/")
            if sep:
                sub.setdefault(first, {})[tail] = spec
            else:
                require(spec.startswith((b"100644 blob ", b"100755 blob ")), "Unexpected mode")
                objects.add(spec.split()[2].decode())
                rows.append(spec + b"\t" + first)
        for directory, children in sub.items():
            rows.append(b"040000 tree " + early_tree(children).encode() + b"\t" + directory)
        return git(dst, "mktree", "--missing", "-z", data=b"\0".join(rows)+b"\0").decode().strip()

    for line in graph:
        h, *parents = line.split()
        if h == MOVE or any(p in newer for p in parents):
            newer.add(h)
            tree, = lines(src, "rev-parse", h + ":novaFS")
            roots.add(tree)
        else:
            entries = {}
            for row in git(src, "ls-tree", "-rz", h, "--", "prototype/novafs", "docs").split(b"\0"):
                if not row:
                    continue
                spec, path = row.split(b"\t", 1)
                if path.startswith(PREFIX) or path in moved:
                    entries[path.removeprefix(PREFIX)] = spec
            tree = early_tree(entries) if entries else None
        trees[h] = tree

    objects.update(lines(src, "rev-list", "--objects", "--no-object-names", *sorted(roots)))
    ids = ("\n".join(sorted(objects))+"\n").encode()
    pack = git(src, "pack-objects", "--stdout", "--window=0", "--no-reuse-delta", data=ids)
    git(dst, "index-pack", "--stdin", data=pack)
    del pack
    records, ancestry, projected = {}, {}, {}
    for line in graph:
        h, *parents = line.split()
        tree = trees[h]
        previous = list(dict.fromkeys(records[p]["target"] for p in parents if records[p]["target"]))
        previous = [p for p in previous if not any(p in ancestry[q] for q in previous if q != p)]
        if tree is None:
            require(not previous, "Unexpected subtree removal")
            new, reason = None, "outside"
        elif len(previous) == 1 and projected[previous[0]] == tree:
            new, reason = previous[0], "unchanged"
        else:
            raw, message = git(src, "cat-file", "commit", h).split(b"\n\n", 1)
            meta = [r for r in raw.split(b"\n") if r.startswith((b"author ", b"committer ", b"encoding "))]
            require(sum(r.startswith(b"author ") for r in meta) == 1 and
                    sum(r.startswith(b"committer ") for r in meta) == 1, "Missing attribution")
            fields = [b"tree " + tree.encode()] + [b"parent " + p.encode() for p in previous] + meta
            body = b"\n".join(fields) + b"\n\n" + message
            new = git(dst, "hash-object", "-t", "commit", "-w", "--stdin", data=body).decode().strip()
            require(git(dst, "cat-file", "commit", new) == body, "Commit mismatch")
            projected[new] = tree
            ancestry[new] = set(previous).union(*(ancestry[p] for p in previous))
            reason = "projected"
        records[h] = dict(target=new, tree=tree, reason=reason)
    tip = records[BASE]["target"]
    require(set(lines(dst, "rev-list", tip)) == set(projected), "Unreachable projected history")
    require(lines(dst, "rev-parse", tip + "^{tree}") == lines(src, "rev-parse", BASE + ":novaFS"),
            "Final subtree differs")
    git(dst, "update-ref", "refs/heads/main", tip, "0"*40)
    git(dst, "read-tree", tip)
    git(dst, "checkout-index", "--all")
    git(dst, "fsck", "--full", "--strict")
    with output.open("x") as f:
        json.dump(dict(source=BASE, tip=tip, revisions=records), f, sort_keys=True, indent=2)
        f.write("\n")
    print(tip, len(projected), len(records))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("project.py SOURCE NEW_REPOSITORY NEW_MAP")
    project(*(P(x).resolve() for x in sys.argv[1:]))
