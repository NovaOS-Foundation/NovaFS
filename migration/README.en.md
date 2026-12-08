# NovaFS v0.9.13 · Lot 02 · Standalone extraction

[Français](README.md) · [Offline reproduction](reproduce.md) · [Historical manual](../README.md) · [T6 limits](../docs/transactions-natives/t6/report.en.md)

## Decision requested

Approve the standalone projection and decide separately whether to prepare integration. The monorepo remains the release authority and still builds its own copy. No integration branch, source retirement or kernel edits in this lot. Only `main` is permanent here.

## Provenance and recovery

The [published source](https://github.com/NaviStorm/NovaOS/tree/84d18d6eaf5a2ae09e5d24386d99ca98ceda0f76/novaFS) is pinned at `84d18d6eaf5a2ae09e5d24386d99ca98ceda0f76`. Pin the pure extraction `f38b6404a2b0a7b14dabf732706744b76b408ebc` for assembly. Its tree `0abbc21df1c355a1b0fc1c17198bd59eab0a7587` exactly equals the source subtree. Documentation and migration tools are separate additions under `.github/` and `migration/`.

The [inventory](inventory.json) records mode, Git blob, size and SHA-256 per path. It covers 57 engine files, 93 lab files, 53 test files, 9 examples, 324 documentation or evidence files and 8 configuration, metadata and notice files. History follows `prototype/novafs/` and the 17 documents moved at reorganisation, then `novaFS/`. Historical report IDs still refer to NovaOS. Resolve paths outside the subtree and [shared instructions](https://github.com/NaviStorm/NovaOS/blob/84d18d6eaf5a2ae09e5d24386d99ca98ceda0f76/AGENTS.md) in the [original layout](https://github.com/NaviStorm/NovaOS/tree/84d18d6eaf5a2ae09e5d24386d99ca98ceda0f76).

The [map](history.json) covers 615 source commits including the tip. Thirteen precede relevant content, 554 keep an earlier projected state and 48 emit commits. State equivalence imports no unrelated changes. Projected ancestry omits duplicate and already covered parents. Author, committer, timestamps with offsets and message bytes match all 48 originals. None carried a commit signature. Original IDs remain authoritative for old evidence. Two projections including one from independent recovery matched. Checks covered 16,235 historical file occurrences and 851 distinct blobs.

The [recovery record](preservation.json) covers audited monorepo references. Keep the encrypted SSD supplement together with the previous bundle and delta. Verify all three digests and retain the key separately. Restore used a fresh repository without shared objects. Tips, reachable commits, objects and strict full fsck passed. Index contents and 18 local file states were checked in recovered archives. Ignored build caches remain in place outside the source backup. Private names, suspended work and recovery paths remain in the private register. No automatic publication of branches or tags. Preserve [MPL-2.0](../LICENSE), notices, access to covered sources and third-party obligations on redistribution. NovaOS integration files stay under their original licence in NovaOS.

## Temporary dependencies

| Scope | Contract and inputs |
|---|---|
| Single engine | `src/lib.rs` uses core and alloc on bare targets. Preserve Device, time::Clock, crypto::Entropy and software backend flags in the Cargo config and service. Library compilation is independent of NovaOS. |
| Darwin | File backend in `lab/device.rs`, CLI, simulator and measurements. Requires a primed Cargo cache, compiler, Apple SDK and Rosetta for x86_64 execution on Apple Silicon. The [register](dependencies.json) pins both lockfiles, temporary Git inputs and 55 distinct verified crate archives with declared licences. Cache excluded from distribution. |
| Test integration | Three T3/T4 suites import arbitration, operations and wire format. The t5-replay example imports temporary storage. Stage [four files](compiled.json) only in a fresh assembly. Use `test --tests` on the standalone checkout. Unfiltered Cargo test can build that example and fail without its historical neighbour. Old Git and full-system recipes still use the monorepo. |
| System | `novaOS/user/novafs` adapts block access and file-v2 to the user service, storage relay, IPC and existing capabilities. Generic VFS remains a [proposal](../docs/vfs-architecture.md). Only the service depends on the engine. The optional identity manifest resolves in the historical assembly without enabling the feature. Driver and kernel sources stay outside this repository. |

## Differential evidence

| Check | Result and scope |
|---|---|
| [Build comparison](comparison.json) | macOS 27.2.1 arm64, Rust and Cargo 1.99.1, offline, identical absolute staging path, successive cold targets. Eight matching normal, build and feature [graphs](graphs.json) after root normalisation. Ten byte-identical files with matching SHA-256, 115.685 s comparative build. Darwin CLI and benchmark on both ISAs, all-feature bare libraries and both default and T3 service ELFs on both targets. Identity applies to this environment. |
| [Executed cases](checks.json) | 184.029 s. Both default bare libraries built. Seven cases on each Darwin ISA, native ARM64 and translated x86_64. Clock, historical migration, interrupted P9 publication with views, encrypted sharing and compression, scrub, P1 fault boundaries and T5 admission all passed. Four cross-ISA P8 to P9 exchanges covered both directions and both sector sizes. Each compared 59,017 bytes and two restores. |
| [Compilation coverage](compiled.json) | 105.272 s. Default standalone tests and assembled all-feature tests and examples compiled for both Darwin ISAs. Compile only in this check. Existing unused-code warnings remain. The initial graph command incorrectly passed --lib to Cargo tree. Initial staging omitted transactions/operations.rs. Corrected recipes passed with fresh targets. |
| Block, IPC and ABI | 48 selectors. Registry, native definitions, block and file contracts, service and relay trees match T6. Kernel builder and other ABI files including networking have since changed. ELF comparisons used the same current integrator on both sides. Full boot remains outside this result. |

All [39 T1–T6 digests](evidence.json) were checked. Tree and relevant artifact identity support reuse only within original profiles. No full QEMU, fault, transaction or performance rerun. No physical tests or new power-loss, throughput or latency claims.

## Preserved guarantees and limits

- P9-512 and P9-4096 preserve disk layout, UTC timestamps and unknown dates. Historical reading depends on profile. P8 to P9 [migration](../docs/novafs-p9-timestamps.md) remains explicit, offline, to a different verified image. Preserve read-only snapshots, writable clones and referenced CoW blocks. Separate key domains, fresh nonces even after abort, authentication before decompression. Native encrypted pool support remains open.
- Exclusive writer, dependencies then F1, alternating anchor then F2 before acknowledgement. Check both generations. An [unverifiable torn pair](../docs/novafs-p9-ancres-dechirees.md) blocks ordinary mounts including reads. Explicit read-only salvage on a copy leaves freshness unknown. Detecting coherent rollback requires an external witness. Flush alone cannot establish atomic anchor updates. PC1 remains a separate experiment. VM cuts on a powered host leave physical power loss R02 open.
- T1 models reservations and completion credit. T2 stages a private CoW batch with barriers. Of 720 cuts per ISA, 632 recovered old state, 76 new state and **12 refused**. T3 arbitrates file-v2 and negotiated operations by rights and object. An engaged publication may finish after client loss. T4 separates volume, receipt and freshness, retaining uncertainty or quarantine where required.
- T5 protects reserves and batches writes. Keep the 6F saturation counterexample. Underprovisioning or pinned blocks can still prevent deletion. T6 closes the experimental profile across four configurations and 16 historical boots. Limits include a wholly new 4 MiB application batch, conditional progress, loaded p99 and per-actor costs. No capability expansion, general destination replacement or production promotion.

## GitHub recovery and Rust paths

The [fresh checkout](checkout.json) of the first publication contains 48 projected revisions and the migration dossier. The six standalone offline builds took 21.617 s. All four Darwin programs kept their hashes across directories. On isolated input copies the verifier rejected a changed lock, a missing lock and an extra module.

**Reproduced difference.** Each default bare Rust archive embeds its checkout path 76 times. Changing directories changed the size by 152 bytes and the digest. This limits direct cross-directory comparisons. The ten same-path comparisons remain valid.

The [controlled repeat](normalized.json) keeps target software options and remaps source and cache prefixes only for final library compilation. Six builds took 16.608 s. For each ISA all three archives from the exported monorepo, independent checkout and GitHub clone then matched byte for byte. Compare hashes within the same profile. This lab recipe leaves production builders untouched. Different compilers or SDKs remain outside the claim.

## Next step subject to approval

1. Only after approval prepare a separate OS branch. Pin URL, pure commit, tree and Cargo locks. Validate clean sources before any parallel Cargo work. Recreate sibling novaFS and novaOS directories only in fresh external staging. Reject missing, altered or substituted inputs. Keep network fetching explicit.
2. Review Makefile, service, identity consumer, lab scripts and NovaCoreUtils preparation which still exports an older pinned subtree. Preserve old recipes, leases and IPC. The kernel builder tracks relative engine paths. Submit any builder change separately with its diff.
3. Compare full assemblies on both ISAs. Retest changed interfaces and conditions. Obtain MOE approval before any retirement in a subsequent isolated commit. Keep evidence, source repository and SHA mapping.
4. Today rollback simply keeps the original build. After future integration restore the prior pin and revert integration commits in reverse order on a review branch. Verify the restored tree, binaries and contracts before publishing. Retain historical references.
