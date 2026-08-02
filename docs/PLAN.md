# tini-git — Development Roadmap

`tinigit` is built one Git concept at a time. Each phase below adds exactly
one piece of the [object model](ARCHITECTURE.md) (blob, tree, commit, refs,
HEAD) and the CLI command(s) that use it. For the "why" behind the project
and what's explicitly out of scope, see [PRD.md](PRD.md); for exact formats
and CLI argument specs, see [SPEC.md](SPEC.md). Once a phase is done, its
source module gets a deep-dive write-up (in Vietnamese) under
[modules/](modules/).

## How to verify a phase

No test framework is required to move a phase forward — two lightweight
checks, applied to every phase:

1. **Scratch script** — a throwaway `.py` file under `demo/` (e.g.
   `demo/scratch_objects.py`) that imports from `src/` without installing,
   calls the new function(s), and prints the result. Run it with
   `python demo/scratch_x.py` and read the output; no assertions needed.
2. **CLI scenario** — a short terminal walkthrough: create a throwaway repo,
   run the new `tinigit` command(s) inside it, check the output/files by eye.
   For commands with a real-Git equivalent (`hash-object`, ...), cross-check
   against `git` directly — the two outputs must match.

Add a formal `pytest` regression test afterward, once a behavior is stable
and worth locking in (see `tests/test_repository.py` for the existing
pattern) — never as a prerequisite to continue to the next phase.

## Status

| # | Phase | Adds | Status |
|---|-------|------|--------|
| 1 | Filesystem, CLI & Repository | `.tinigit/` layout, `Repository.init` / `.find` | Done (cleanup below) |
| 2 | Hash-Object & Blob | Content-addressable object store | Not started |
| 3 | Tree | Directory snapshots | Not started |
| 4 | Commit | History, `tinigit commit` | Not started |
| 5 | HEAD | Symbolic ref, detached HEAD, `tinigit status` | Not started |
| 6 | Branch | `tinigit branch` (list/create/delete) | Not started |
| 7 | Checkout | `tinigit checkout` | Not started |
| 8 | Log | `tinigit log` | Not started |
| 9 | Diff | `tinigit diff` | Not started |
| 10 | Merge | Three-way merge, conflict markers | Not started |
| 11 | Remote | `tinigit push` / `pull` (local remotes) | Not started |
| 12 | Garbage Collection | `tinigit gc` — prune unreachable objects | Not started |
| 13 | Packfile | `.pack` / `.idx` storage | Not started |
| 14 | Performance | Benchmarks, caching | Not started |

---

## Phase 1 — Filesystem, CLI & Repository

**Objective:** A `Repository` class that initializes a `.tinigit/` directory
structure and locates an existing repo by walking up the filesystem, wired
into a CLI entry-point.

**Done:**
- `Repository.__init__` / `gitdir_path` / `Repository.init` / `Repository.find`
- `tinigit init [path]`

**Cleanup before Phase 2:**
- [ ] Test case: `find()` with no `.tinigit/` anywhere → should raise
- [ ] Test case: `.tinigit` exists but is a *file* → `find()` should skip and keep walking up
- [ ] `tinigit status` — print repo root + current branch (reads `HEAD`)

## Phase 2 — Hash-Object & Blob

**Objective:** Store any byte sequence as a blob under `.tinigit/objects/`,
addressed by the SHA-1 of a Git-style header + content. See
[ARCHITECTURE.md §1](ARCHITECTURE.md#1-content-addressable-storage-blobs).

- [ ] `objects.hash_object(data, obj_type) -> sha` — header is
      `f"{obj_type} {len(data)}\0"` + `data`, hashed as one blob
- [ ] `objects.write_object(repo, data, obj_type) -> sha` — zlib-compress, write to `objects/<2>/<38>`
- [ ] `objects.read_object(repo, sha) -> (obj_type, content)`
- [ ] `tinigit hash-object <file>`
- [ ] `tinigit cat-file -p <sha>`
- [ ] Cross-check: `tinigit hash-object` output matches real `git hash-object` for the same file

## Phase 3 — Tree

**Objective:** Represent a directory as an ordered list of `(mode, name, sha)`
entries pointing to blobs/subtrees. See [ARCHITECTURE.md §2](ARCHITECTURE.md#2-tree--a-directory-snapshot).

- [ ] `tree.write_tree(repo, path) -> sha` — recursive
- [ ] `tree.read_tree(repo, sha) -> list[(mode, name, sha)]`
- [ ] `tinigit write-tree`
- [ ] `tinigit ls-tree <sha>`

## Phase 4 — Commit

**Objective:** Link a tree to author/message/parent metadata. See
[ARCHITECTURE.md §3](ARCHITECTURE.md#3-commit--a-snapshot-with-history).

- [ ] `commit.write_commit(repo, tree_sha, parent_sha, author, message) -> sha`
- [ ] `commit.read_commit(repo, sha) -> dict`
- [ ] `tinigit commit -m "message"` — writes tree, writes commit, updates the current branch ref

## Phase 5 — HEAD

**Objective:** Manage `HEAD` as a symbolic ref, including detached HEAD. See
[ARCHITECTURE.md §4](ARCHITECTURE.md#4-refs-and-head--named-pointers).

- [ ] `head.read_head(repo) -> ("ref", "refs/heads/master") | ("sha", "<sha>")`
- [ ] `head.write_head(repo, target)`
- [ ] `tinigit status` reports `On branch <name>` or `HEAD detached at <sha>`

## Phase 6 — Branch

**Objective:** Branches are files under `.tinigit/refs/heads/` containing a commit SHA.

- [ ] `tinigit branch` — list, mark current with `*`
- [ ] `tinigit branch <name>` — create at current commit
- [ ] `tinigit branch -d <name>` — delete

## Phase 7 — Checkout

**Objective:** Resolve a ref or SHA to a commit, restore its tree onto disk, update `HEAD`.

- [ ] Resolve ref/SHA → commit → tree
- [ ] Restore working directory from tree
- [ ] `tinigit checkout <branch|sha>` (branch → updates `HEAD` symbolically; SHA → detached)
- [ ] `tinigit checkout -b <name>` — create + switch in one step

## Phase 8 — Log

**Objective:** Walk `parent` links from HEAD backward.

- [ ] `tinigit log` — SHA, author, date, message per commit

## Phase 9 — Diff

**Objective:** Compare two tree snapshots.

- [ ] Walk both trees → added / removed / modified files
- [ ] Line-level diff for modified files
- [ ] `tinigit diff <sha1> <sha2>`

## Phase 10 — Merge

**Objective:** Three-way merge between two diverged branches.

- [ ] Find common ancestor (merge base)
- [ ] Three-way merge per file: base + ours + theirs
- [ ] Conflict markers: `<<<<<<<` / `=======` / `>>>>>>>`
- [ ] `tinigit merge <branch>`

## Phase 11 — Remote (push / pull)

**Objective:** Transfer objects and refs between two local repositories.

- [ ] `tinigit push <remote-path>` — copy missing objects, update remote refs
- [ ] `tinigit pull <remote-path>` — fetch missing objects, fast-forward local refs

## Phase 12 — Garbage Collection

**Objective:** Delete objects unreachable from any ref.

- [ ] Walk all refs → reachable SHA set (commits → trees → blobs)
- [ ] Delete objects not in that set
- [ ] `tinigit gc` — report objects removed

## Phase 13 — Packfile

**Objective:** Pack loose objects into a single `.pack` + `.idx`.

- [ ] Packfile write: collect loose objects, delta-compress
- [ ] Packfile read + index lookup
- [ ] `tinigit gc` packs after pruning

## Phase 14 — Performance Optimization

**Objective:** Profile and optimize for large repositories.

- [ ] Benchmark on a repo with thousands of objects
- [ ] Flat-file index to avoid repeated tree walks
- [ ] In-memory object cache for repeated `read_object` calls
