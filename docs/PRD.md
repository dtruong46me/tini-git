# PRD — Product Requirements

This page defines *why* `tini-git` exists, who it's for, and what it
deliberately does not try to be. For *how* the internals work, see
[ARCHITECTURE.md](ARCHITECTURE.md). For *what gets built when*, see
[PLAN.md](PLAN.md).

## Problem

Git is used daily but its internals — the object model, refs, the commit
graph — are usually treated as a black box. The best way to actually
understand them is to rebuild them, one real concept at a time, and see the
result on disk after every step.

## Goal

Build a working, minimal Git implementation from scratch in Python, where
every command maps directly to a specific, understood piece of the
[object model](ARCHITECTURE.md): blob, tree, commit, refs, HEAD.

## Target user

The author, learning Git internals by building them. Secondary audience:
anyone else reading the code to learn the same thing. This is not built for
production use or for other tools to depend on.

## Scope — what `tinigit` does

- A content-addressable object store (blob / tree / commit), matching real
  Git's on-disk format closely enough to cross-check with the real `git`
  CLI (see [SPEC.md](SPEC.md)).
- Local, single-user workflows: init, hash-object, commit, branch, checkout,
  log, diff, merge.
- Local-to-local remote simulation: push/pull between two repos on the same
  filesystem.
- Basic housekeeping: garbage collection, packfiles.

The full breakdown and current status of each of these lives in
[PLAN.md](PLAN.md).

## Non-goals

- **Not a Git replacement.** No intent to match Git's performance, feature
  set, or edge-case handling.
- **No network protocol.** No `git://`, SSH, or HTTP smart/dumb protocol
  support — "remote" means another path on disk.
- **No index/staging area semantics beyond what's needed to commit.** No
  partial staging, no `git add -p`.
- **No rebase, cherry-pick, stash, submodules, hooks, or attributes.**
- **No Windows/POSIX permission-bit fidelity.** File mode handling is
  simplified (see [SPEC.md](SPEC.md) for what's actually tracked).
- **Not optimized until Phase 14.** Correctness and clarity come first;
  performance is an explicit, separate, later phase.

## Success criteria

A phase is considered done when:

1. Its CLI command(s) work end-to-end on a real directory tree.
2. Where a real-Git equivalent exists (e.g. `hash-object`, `write-tree`),
   output is cross-checked to match `git`'s own output for the same input.
3. It's verified using the pattern in [PLAN.md § How to verify a phase](PLAN.md#how-to-verify-a-phase).

The project as a whole is "done enough" when Phase 10 (Merge) works: init,
commit, branch, checkout, log, diff, and merge cover the everyday Git
workflow. Phases 11–14 (remote, gc, packfile, performance) are extensions
past that point, not required for the core goal.
