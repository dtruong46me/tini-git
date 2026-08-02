# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

`tini-git` is an educational, from-scratch reimplementation of Git's core
internals in Python. The point of the project is to understand *how* Git
works by rebuilding it, phase by phase — not to produce a production-grade
tool. See `docs/PRD.md` for full scope and explicit non-goals (no network
protocol, no rebase/stash/submodules, no perf work before the object model
is done).

**Naming:** the repo/project is `tini-git` (hyphen). The installed CLI
command and the Python package are `tinigit` (no hyphen — Python identifiers
can't contain hyphens). `pyproject.toml` name, `src/tinigit/`, and the
`tinigit` command are all intentional, not a typo.

## Commands

```bash
# Install in editable mode (use a dedicated venv/conda env, not base)
pip install -e .

# Run the CLI once installed
tinigit -h
tinigit init [path]

# Run without installing (from repo root)
python -m tinigit.cli -h            # or: PYTHONPATH=src python -m tinigit.cli -h

# Tests
pip install pytest
pytest -v tests/
pytest -v tests/test_repository.py::test_init_repository   # single test

# Build / publish (see docs/PUBLISHING.md for the full release process)
pip install --upgrade build twine
python -m build
```

There is no lint/format tooling configured yet.

## Architecture

Everything in this project is a read or write against four primitives:
**blob**, **tree**, **commit**, **refs/HEAD**. Every CLI command (existing or
planned) is just a different way of creating, walking, or repointing these.
Full conceptual explanation: `docs/ARCHITECTURE.md`. Exact on-disk byte
formats and CLI argument specs: `docs/SPEC.md`.

- `.tinigit/objects/<sha[:2]>/<sha[2:]>` — content-addressable store for
  blob/tree/commit objects (SHA-1 of a Git-style header + content, then
  zlib-compressed). Loose-object format matches real Git, so output is
  meant to be cross-checked against `git hash-object` / `git cat-file`.
- `.tinigit/refs/heads/<branch>` — a branch is just a file containing a
  commit SHA.
- `.tinigit/HEAD` — either `ref: refs/heads/<branch>` (symbolic ref) or a
  raw SHA (detached HEAD).

### Source layout (`src/tinigit/`)

One module per core Git concept, added as the roadmap in `docs/PLAN.md`
progresses:

- `repository.py` — the only module implemented so far. `Repository` class:
  resolves `worktree`/`gitdir` paths, `Repository.init(path)` scaffolds
  `.tinigit/` (`objects/`, `refs/heads/`, `HEAD`), `Repository.find(path)`
  walks up from any subdirectory to locate an existing repo (mirrors real
  Git's behavior of working from any nested directory). All internal paths
  go through `repo.gitdir_path(*parts)` — this is the single chokepoint for
  `.tinigit/` layout; don't hardcode `.tinigit/...` paths elsewhere.
- `cli.py` — argparse entry point (`tinigit = "tinigit.cli:main"` in
  `pyproject.toml`), dispatches to `Repository` methods. Currently only
  wires up `init`.

Planned modules (not yet created): `objects.py` (blob store), `tree.py`,
`commit.py`, `head.py` — see `docs/PLAN.md` for the phase each belongs to
and `docs/SPEC.md` for the exact format each must implement.

### Documentation map (`docs/`)

- `PRD.md` — why the project exists, scope, non-goals, success criteria.
- `ARCHITECTURE.md` — conceptual explanation of the object model.
- `SPEC.md` — authoritative exact formats (object header, tree entry, commit
  text, HEAD/refs) and the full CLI argument spec table (implemented vs.
  planned).
- `PLAN.md` — phase-by-phase roadmap with status, and the "how to verify a
  phase" pattern (scratch script + CLI scenario, no test framework required
  to move forward — see below).
- `PUBLISHING.md` — PyPI release process.
- `modules/` — Vietnamese-language, per-module deep dives written *after* a
  phase is done, always structured as: Tổng quan → Tại sao cần module này →
  Giải thích chi tiết (function-by-function, always answering *why*) → Các
  quyết định thiết kế đáng chú ý → Liên hệ với phần tiếp theo → Tham khảo.
  When a new phase's module is completed, add `docs/modules/0N-name.md`
  following this same structure and update `docs/modules/README.md`'s
  index table.

## Verifying changes (the project's actual testing convention)

Two lightweight layers are used *for every phase*, not just formal tests:

1. **Scratch script** — a throwaway `.py` file under `demo/` (e.g.
   `demo/scratch_objects.py`) that does `sys.path.insert(0, "src")`, imports
   from `tinigit`, calls the new function(s), and prints the result. Run
   with `python demo/scratch_x.py`, read the output — no assertions needed.
   These are throwaway and never imported by the package.
2. **CLI scenario** — a short terminal walkthrough in a throwaway repo
   directory, checking output/files by eye. For any command with a real-Git
   equivalent (`hash-object`, `write-tree`, ...), cross-check the output
   against real `git` for the same input — they must match exactly, since
   the on-disk format is deliberately Git-compatible.

Add a formal `pytest` test afterward once a behavior is stable and worth
locking in as a regression guard (see `tests/test_repository.py` for the
existing pattern — uses `tmp_path`) — never as a prerequisite to continue to
the next phase.

## Project conventions

- Every phase in `docs/PLAN.md` adds exactly one Git concept and the CLI
  command(s) that use it — don't jump ahead and implement multiple phases'
  worth of surface area in one change.
- Keep the loose-object format (`docs/SPEC.md` §2) byte-exact to real Git's,
  since cross-checking against `git` is the primary correctness check.
- No icons/emoji in documentation.
