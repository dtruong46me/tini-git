# tini-git — Development Roadmap

This document tracks the full development plan for `tini-git`, organized by phase. Each phase has clear objectives, expected outputs, and a checklist of tasks to complete before moving on.

---

## Phase 1 — Filesystem, CLI & Repository

**Objective:** Establish the foundational skeleton: a `Repository` class that can initialize a `.tinigit/` directory structure and locate an existing repository by walking up the filesystem. Wire everything together through a CLI entry-point.

**Expected output:**
- `tinigit init [path]` creates a valid `.tinigit/` directory with `objects/`, `refs/heads/`, and `HEAD`
- `Repository.find()` can discover a repo from any subdirectory
- All 4 core test cases pass in `tests/test_repository.py`

**Status: ✅ Completed (cleanup items remain)**

### Core implementation
- [x] `Repository.__init__` — stores `worktree` as absolute path, derives `gitdir = worktree/.tinigit`
- [x] `Repository.gitdir_path(*parts)` — builds paths inside `.tinigit/` (e.g. `gitdir_path("refs", "heads")`)
- [x] `Repository.init(path)` — creates `.tinigit/objects/`, `.tinigit/refs/heads/`, writes `HEAD` with `ref: refs/heads/master\n`
- [x] `Repository.find(path)` — walks up the directory tree checking for `.tinigit/` via `os.path.isdir()`; raises `Exception` at filesystem root
- [x] `cli.py` — `tinigit init [path]` subcommand wired to `Repository.init()`

### Tests — `tests/test_repository.py`
- [x] `test_init_repository` — init creates all expected dirs and files with correct content
- [x] `test_init_existing_repository` — calling init twice raises `Exception` matching "Repository already exists"
- [x] `test_find_repository` — `find()` from a nested subdirectory returns the correct `worktree`
- [ ] `test_find_no_repository` — `find()` outside any repo raises `Exception` *(add this case)*
- [ ] `test_find_gitdir_is_file` — `.tinigit` exists but is a file, not a directory — verify `find()` treats this as "not found" and keeps walking up

### Cleanup before Phase 2
- [ ] Confirm `Repository.__init__` calls `os.path.abspath(worktree)` — prevents path resolution bugs when the caller passes a relative path
- [ ] Implement `tinigit status` — prints repo root (via `Repository.find(".")`) and current branch (read and parse `HEAD`)
- [ ] Confirm the package is installed in a dedicated env, not base — run `pip show tinigit` to verify

---

## Phase 2 — Hash Object & Blob

**Objective:** Implement Git's content-addressable object storage. Any sequence of bytes can be stored as a "blob" object whose name is the SHA-1 hash of its content. Two files with identical content share one object on disk.

**Expected output:**
- `tinigit hash-object <file>` writes a compressed blob to `.tinigit/objects/<2>/<38>` and prints the 40-char SHA
- `tinigit cat-file -p <sha>` reads, decompresses, and prints the original content
- SHA produced by `tinigit hash-object` matches `git hash-object` on the same file

**Status: 🔲 Not started**

### B1 — Background knowledge (verify understanding before coding)
- [ ] SHA-1: any-length input → fixed 40-character hex digest
- [ ] Content Addressable Storage (CAS): the storage key *is* the hash of the content itself — same content = same address, always
- [ ] Why Git splits the first 2 hex chars as a subdirectory (`objects/ab/cdef...`): avoids millions of files in a single flat directory (filesystem limits, slow directory listing)
- [ ] Python `zlib.compress` / `zlib.decompress` — review the API before writing `write_object`

### B2 — Module design
- [ ] Create `src/tinigit/objects.py`
- [ ] `objects.py` is responsible *only* for reading/writing objects inside `.tinigit/objects/` — it receives `repo` as a parameter and knows nothing else about `Repository` internals (same separation-of-concerns as `repository.py`)

### B3 — Implementation (do in order, test each step before proceeding)
- [ ] `hash_object(data: bytes, obj_type: str) -> str` — compute SHA-1, no file I/O yet; use this to verify the algorithm in isolation
- [ ] Build the Git object header: `f"{obj_type} {len(data)}\0"` prepended to `data`, *then* hash the full combined bytes — **this is the most common mistake**; write a dedicated unit test for this step before continuing
- [ ] `write_object(repo, data: bytes, obj_type: str) -> str` — zlib-compress the full header+content, write to `objects/<2 chars>/<38 chars>`, return SHA
- [ ] `read_object(repo, sha: str) -> tuple[str, bytes]` — read file, decompress, parse header at the null byte, return `(obj_type, content)`
- [ ] Handle missing subdirectory: create `objects/ab/` with `os.makedirs(..., exist_ok=True)` before writing

### B4 — CLI integration
- [ ] Add `tinigit hash-object <file>` — reads file bytes, calls `write_object`, prints SHA to stdout
- [ ] Add `tinigit cat-file -p <sha>` — calls `read_object`, prints content to stdout

### B5 — Tests — `tests/test_objects.py`
- [ ] Hashing the same content twice returns the same SHA (idempotency)
- [ ] Two files with different names but identical content produce exactly one object in `.tinigit/objects/` (core CAS property)
- [ ] `cat-file -p <sha>` after `hash-object <file>` returns the exact original bytes

### B6 — Internal inspection (manual, not automated)
- [ ] Run `tinigit hash-object hello.txt`, then open `.tinigit/objects/xx/yyyy...` with a hex viewer or:
  ```python
  import zlib
  print(zlib.decompress(open(".tinigit/objects/xx/yyyy...", "rb").read()))
  ```
  Confirm the raw `blob <size>\0...` header with your own eyes
- [ ] Cross-check against real Git: `git hash-object hello.txt` on the same file must produce the **identical SHA** — if it differs, the header format or hashing order is wrong

---

## Phase 3 — Tree

**Objective:** Represent directory snapshots as Tree objects — a list of entries, each pointing to a blob (file) or another tree (subdirectory) by SHA.

**Expected output:**
- `tinigit write-tree` serializes the working directory into a Tree object and prints its SHA
- `tinigit ls-tree <sha>` lists the mode, type, SHA, and name of each entry in a Tree

**Status: 🔲 Not started**

- [ ] Design the Tree object binary format (mode + space + name + null + raw 20-byte SHA per entry)
- [ ] `write_tree(repo, path)` — recursively build Tree objects from the working directory
- [ ] `read_tree(repo, sha)` — parse a Tree object back into entries
- [ ] `tinigit write-tree`
- [ ] `tinigit ls-tree <sha>`
- [ ] Tests: round-trip write → read returns identical entries

---

## Phase 4 — Commit

**Objective:** Link a Tree snapshot to a Commit object that records author, timestamp, commit message, and an optional parent Commit SHA.

**Expected output:**
- `tinigit commit -m "message"` creates a Commit object pointing to the current tree and updates `HEAD`

**Status: 🔲 Not started**

- [ ] Design the Commit object text format (tree, parent, author, committer, blank line, message)
- [ ] `write_commit(repo, tree_sha, parent_sha, author, message)` — serialize and store
- [ ] `read_commit(repo, sha)` — parse back into fields
- [ ] Update `HEAD` (and the current branch ref) after commit
- [ ] `tinigit commit -m "message"`
- [ ] Tests: commit SHA is stable for identical inputs; parent chain is preserved

---

## Phase 5 — HEAD

**Objective:** Properly manage the `HEAD` pointer — a symbolic reference that tracks the currently checked-out branch.

**Status: 🔲 Not started**

- [ ] `read_head(repo)` — parse `HEAD` as either a symbolic ref (`ref: refs/heads/<branch>`) or a detached SHA
- [ ] `write_head(repo, ref_or_sha)` — update `HEAD`
- [ ] `tinigit status` shows detached HEAD state when applicable

---

## Phase 6 — Branch

**Objective:** Create and delete named branches (refs stored under `refs/heads/`).

**Status: 🔲 Not started**

- [ ] `tinigit branch <name>` — create a branch pointing to the current commit
- [ ] `tinigit branch -d <name>` — delete a branch ref
- [ ] `tinigit branch` (no args) — list all branches, mark current with `*`

---

## Phase 7 — Checkout

**Objective:** Restore the working directory to the state of a given commit or branch, and update `HEAD`.

**Status: 🔲 Not started**

- [ ] `tinigit checkout <branch|sha>` — resolve ref or SHA → Commit → Tree, restore files to disk
- [ ] Update `HEAD` to the target branch or enter detached HEAD mode
- [ ] Tests: after checkout, working directory matches the committed snapshot

---

## Phase 8 — Log

**Objective:** Walk the commit chain from HEAD and display commit history.

**Status: 🔲 Not started**

- [ ] `tinigit log` — prints SHA, author, date, and message for each commit in reverse-chronological order

---

## Phase 9 — Diff

**Objective:** Compare two snapshots and show which lines were added or removed.

**Status: 🔲 Not started**

- [ ] `tinigit diff <sha1> <sha2>` — compare the trees of two commits line by line

---

## Phase 10 — Merge

**Objective:** Combine two diverged branches using a three-way merge. Detect and report conflicts.

**Status: 🔲 Not started**

- [ ] Find the common ancestor (merge base)
- [ ] Three-way merge at the file level
- [ ] Mark conflict regions in the working directory
- [ ] `tinigit merge <branch>`

---

## Phase 11 — Remote (push / pull)

**Objective:** Simulate a remote repository; transfer objects and synchronize refs.

**Status: 🔲 Not started**

- [ ] `tinigit push <remote>` — send missing objects and update remote refs
- [ ] `tinigit pull <remote>` — fetch objects and fast-forward local refs

---

## Phase 12 — Garbage Collection

**Objective:** Find and remove objects that are no longer reachable from any ref.

**Status: 🔲 Not started**

- [ ] Walk all refs to collect reachable SHAs
- [ ] Delete unreachable object files
- [ ] `tinigit gc`

---

## Phase 13 — Packfile

**Objective:** Pack loose objects into a single compressed file to reduce storage and improve I/O efficiency.

**Status: 🔲 Not started**

- [ ] Implement packfile read/write (`.pack` + `.idx`)
- [ ] Delta compression between similar objects

---

## Phase 14 — Performance Optimization

**Objective:** Profile and optimize hot paths — I/O, index lookups, and in-memory caching.

**Status: 🔲 Not started**

- [ ] Benchmark current I/O on large repos
- [ ] Introduce a flat-file index structure
- [ ] Add an in-memory object cache for repeated reads