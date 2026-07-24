# tini-git — Development Roadmap

Each phase has an **objective**, a **checklist** of things to implement, and a **verify** section with concrete ways to confirm it works — either by running a Python scratch file or by going through a CLI scenario step by step.

---

## Phase 1 — Filesystem, CLI & Repository

**Objective:** Build the foundational skeleton. A `Repository` class that can initialize a `.tinigit/` directory structure and locate an existing repo by walking up the filesystem. Wire it into a CLI entry-point.

**Status: ✅ Completed (cleanup items remain)**

### Checklist

#### Core implementation
- [x] `Repository.__init__` — stores `worktree` as absolute path, derives `gitdir = worktree/.tinigit`
- [x] `Repository.gitdir_path(*parts)` — builds paths inside `.tinigit/`
- [x] `Repository.init(path)` — creates `.tinigit/objects/`, `.tinigit/refs/heads/`, writes `HEAD`
- [x] `Repository.find(path)` — walks up the directory tree via `os.path.isdir()`; raises at filesystem root
- [x] `cli.py` — `tinigit init [path]` wired to `Repository.init()`

#### Cleanup (do before Phase 2)
- [ ] Confirm `Repository.__init__` uses `os.path.abspath(worktree)` so relative paths are always resolved
- [ ] Add test case: `find()` when there is no `.tinigit/` anywhere — should raise `Exception`
- [ ] Add test case: `.tinigit` exists but is a *file*, not a directory — `find()` should skip it and keep walking up
- [ ] Implement `tinigit status` — print current repo root and current branch name (read from `HEAD`)
- [ ] Confirm package is installed in a dedicated env: `pip show tinigit` should not say `base`

### Verify

#### Python scratch test

Create `demo/scratch_repository.py` and run it with `python demo/scratch_repository.py`:

```python
import sys, os, shutil
sys.path.insert(0, "src")

from tinigit.repository import Repository

# --- Test 1: init
target = "demo/myrepo"
if os.path.exists(target):
    shutil.rmtree(target)

repo = Repository.init(target)
print("[init] worktree:", repo.worktree)
print("[init] gitdir  :", repo.gitdir)
print("[init] HEAD    :", open(repo.gitdir_path("HEAD")).read().strip())

# --- Test 2: find from a nested subdirectory
nested = os.path.join(target, "src", "lib")
os.makedirs(nested, exist_ok=True)

found = Repository.find(nested)
print("[find] found worktree:", found.worktree)

# --- Test 3: init twice should fail
try:
    Repository.init(target)
    print("[double-init] ERROR: should have raised")
except Exception as e:
    print("[double-init] correctly raised:", e)
```

**Expected output:**
```
[init] worktree: D:\Projects\tini-git\demo\myrepo
[init] gitdir  : D:\Projects\tini-git\demo\myrepo\.tinigit
[init] HEAD    : ref: refs/heads/master
[find] found worktree: D:\Projects\tini-git\demo\myrepo
[double-init] correctly raised: Repository already exists at ...
```

#### CLI scenario

```powershell
# 1. Go to the demo folder and create a test repo
cd D:\Projects\tini-git\demo
mkdir test_cli && cd test_cli

# 2. Check help
tinigit -h

# 3. Initialize
tinigit init
```

**Checkpoint — `tinigit -h`:**
```
usage: tinigit [-h] {init} ...
tini-git: A tiny git implementation
positional arguments:
  {init}
    init      Initialize a new, empty repository.
```

**Checkpoint — `tinigit init`:**
```
Initialized empty tini-git repository in ...\test_cli\.tinigit
```

**Checkpoint — directory structure created:**
```
test_cli/
└── .tinigit/
    ├── HEAD          ← contains: ref: refs/heads/master
    ├── objects/
    └── refs/
        └── heads/
```

```powershell
# 4. Try init a second time — should print an error
tinigit init
# Expected: Error: Repository already exists at ...

# 5. Go into a subdirectory — status should still find the repo
mkdir subdir && cd subdir
tinigit status
# Expected: repo root + current branch printed
```

---

## Phase 2 — Hash Object & Blob

**Objective:** Implement Git's content-addressable object storage. Any byte sequence is stored as a "blob" object under `.tinigit/objects/`. The filename is the SHA-1 hash of the content (with Git's header prepended). Two files with identical content share exactly one object on disk.

**Status: 🔲 Not started**

### Checklist

#### B1 — Background knowledge
- [ ] SHA-1: any-length input → fixed 40-hex-char digest
- [ ] Content Addressable Storage (CAS): the storage address *is* the hash of the content
- [ ] Why Git splits `objects/ab/cdef...`: avoids one directory with millions of entries (filesystem limits, slow listing)
- [ ] `zlib.compress` / `zlib.decompress` in Python — try it in a scratch file first

#### B2 — Create `src/tinigit/objects.py`
- [ ] File created with correct module structure
- [ ] Responsibility: read/write objects inside `.tinigit/objects/` only — receives `repo` as a parameter, knows nothing else about `Repository` internals

#### B3 — Implement functions (in order — run and check each before the next)
- [ ] `hash_object(data: bytes, obj_type: str) -> str` — SHA-1 only, no file I/O
- [ ] Correct Git header format: `f"{obj_type} {len(data)}\0"` + `data`, *then* SHA-1 the combined bytes — easy to get wrong, verify this step alone before continuing
- [ ] `write_object(repo, data: bytes, obj_type: str) -> str` — zlib-compress, write to `objects/<2>/<38>`, return SHA
- [ ] `read_object(repo, sha: str) -> tuple[str, bytes]` — read, decompress, split at `\0`, return `(obj_type, content)`
- [ ] `os.makedirs(path, exist_ok=True)` before writing so the subdirectory is created automatically

#### B4 — CLI commands
- [ ] `tinigit hash-object <file>` — read file, call `write_object`, print SHA
- [ ] `tinigit cat-file -p <sha>` — call `read_object`, print content

### Verify

#### Python scratch test — step by step

Run `demo/scratch_objects.py` after each B3 step:

```python
import sys, os, shutil, hashlib, zlib
sys.path.insert(0, "src")

from tinigit.repository import Repository
from tinigit import objects  # once objects.py exists

# Setup: fresh repo
target = "demo/obj_test"
if os.path.exists(target):
    shutil.rmtree(target)
repo = Repository.init(target)

# --- Step 1: verify hash_object returns a 40-char hex string
data = b"hello world"
sha = objects.hash_object(data, "blob")
print("[hash] sha:", sha)
print("[hash] length:", len(sha))   # must be 40

# --- Step 2: verify the header format is correct
# Build the header manually the same way objects.py should
header = f"blob {len(data)}\0".encode()
full = header + data
expected_sha = hashlib.sha1(full).hexdigest()
print("[header] expected:", expected_sha)
print("[header] match   :", sha == expected_sha)

# --- Step 3: write_object — check the file actually appears on disk
sha2 = objects.write_object(repo, data, "blob")
obj_path = repo.gitdir_path("objects", sha2[:2], sha2[2:])
print("[write] file exists:", os.path.exists(obj_path))

# --- Step 4: read back and compare
raw = open(obj_path, "rb").read()
decompressed = zlib.decompress(raw)
print("[raw]  decompressed:", decompressed)   # should be b"blob 11\x00hello world"

obj_type, content = objects.read_object(repo, sha2)
print("[read] type   :", obj_type)    # blob
print("[read] content:", content)     # b"hello world"

# --- Step 5: CAS property — same content hashed twice = one file on disk
sha3 = objects.write_object(repo, data, "blob")
print("[CAS]  same sha:", sha2 == sha3)
obj_count = sum(
    len(files) for _, _, files in os.walk(repo.gitdir_path("objects"))
)
print("[CAS]  object count:", obj_count)  # must be 1, not 2
```

**Expected output:**
```
[hash] sha: 95d09f2b10159347eece71399a7e2e907ea3df4f
[hash] length: 40
[header] expected: 95d09f2b10159347eece71399a7e2e907ea3df4f
[header] match   : True
[write] file exists: True
[raw]  decompressed: b'blob 11\x00hello world'
[read] type   : blob
[read] content: b'hello world'
[CAS]  same sha: True
[CAS]  object count: 1
```

> If `[header] match` is `False`, the header string or the order of hashing is wrong. Fix `hash_object` before writing any files.

#### CLI scenario

```powershell
# Setup: go into an already-initialized repo
cd D:\Projects\tini-git\demo\test_cli

# Create a test file
echo "hello tini-git" > hello.txt

# Hash and store it
tinigit hash-object hello.txt
```

**Checkpoint:**
```
<40-char SHA printed here>
e.g. 8ab686eafeb1f44702738c8b0f24f2567c36da6d
```

```powershell
# Read it back
tinigit cat-file -p 8ab686eafeb1f44702738c8b0f24f2567c36da6d
```

**Checkpoint:**
```
hello tini-git
```

```powershell
# Cross-check with real Git (if Git is installed)
git hash-object hello.txt
```

**Checkpoint:** The SHA printed by `git hash-object` must be **identical** to the one from `tinigit hash-object`. If they differ, the header format or hashing order is wrong.

```powershell
# Inspect the raw object manually
python -c "
import zlib, sys
sha = sys.argv[1]
path = f'.tinigit/objects/{sha[:2]}/{sha[2:]}'
print(zlib.decompress(open(path, 'rb').read()))
" 8ab686eafeb1f44702738c8b0f24f2567c36da6d
```

**Checkpoint:**
```
b'blob 15\x00hello tini-git\n'
```

---

## Phase 3 — Tree

**Objective:** Represent a directory snapshot as a Tree object — an ordered list of entries, each pointing to a blob (file) or sub-tree (directory) by SHA.

**Status: 🔲 Not started**

### Checklist
- [ ] Understand the Tree binary format: each entry is `<mode> <name>\0<20-byte raw SHA>`
- [ ] `write_tree(repo, path)` — recursively build and store Tree objects; return root SHA
- [ ] `read_tree(repo, sha)` — parse raw bytes back into a list of `(mode, name, sha)` entries
- [ ] `tinigit write-tree` — serialize the working directory, print root tree SHA
- [ ] `tinigit ls-tree <sha>` — print each entry as `<mode> <type> <sha>\t<name>`

### Verify

#### Python scratch test

```python
# demo/scratch_tree.py
import sys, os, shutil
sys.path.insert(0, "src")

from tinigit.repository import Repository
from tinigit import objects, tree  # once tree.py exists

target = "demo/tree_test"
if os.path.exists(target):
    shutil.rmtree(target)
repo = Repository.init(target)

# Create some files in the worktree
os.makedirs(os.path.join(target, "src"), exist_ok=True)
open(os.path.join(target, "README.md"), "w").write("# hello\n")
open(os.path.join(target, "src", "main.py"), "w").write("print('hi')\n")

# Write tree and print SHA
sha = tree.write_tree(repo, target)
print("[write-tree] sha:", sha)

# Read it back
entries = tree.read_tree(repo, sha)
for mode, name, entry_sha in entries:
    print(f"  {mode} {name} {entry_sha}")
```

#### CLI scenario

```powershell
cd D:\Projects\tini-git\demo\test_cli

# Write the current directory as a tree
tinigit write-tree
```

**Checkpoint:**
```
<tree SHA>
```

```powershell
tinigit ls-tree <tree SHA>
```

**Checkpoint:**
```
100644 blob 8ab686ea...    hello.txt
```

---

## Phase 4 — Commit

**Objective:** Link a Tree snapshot to a Commit object that records author, timestamp, message, and optionally a parent commit SHA. After committing, `HEAD` and the current branch ref point to the new commit.

**Status: 🔲 Not started**

### Checklist
- [ ] Understand the Commit text format: `tree <sha>`, `parent <sha>` (optional), `author ...`, `committer ...`, blank line, message
- [ ] `write_commit(repo, tree_sha, parent_sha, author, message)` — serialize and store
- [ ] `read_commit(repo, sha)` — parse text format back into a dict
- [ ] Update branch ref in `refs/heads/<branch>` after commit
- [ ] `tinigit commit -m "message"` — calls `write_tree`, then `write_commit`, updates `HEAD`

### Verify

#### Python scratch test

```python
# demo/scratch_commit.py
import sys, os, shutil
sys.path.insert(0, "src")

from tinigit.repository import Repository
from tinigit import objects, tree, commit  # once commit.py exists

target = "demo/commit_test"
if os.path.exists(target):
    shutil.rmtree(target)
repo = Repository.init(target)
open(os.path.join(target, "hello.txt"), "w").write("hello\n")

tree_sha = tree.write_tree(repo, target)
commit_sha = commit.write_commit(
    repo,
    tree_sha=tree_sha,
    parent_sha=None,
    author="Dev <dev@example.com>",
    message="Initial commit"
)
print("[commit] sha:", commit_sha)

# Read it back
data = commit.read_commit(repo, commit_sha)
print("[commit] tree   :", data["tree"])
print("[commit] author :", data["author"])
print("[commit] message:", data["message"])
```

#### CLI scenario

```powershell
cd D:\Projects\tini-git\demo\test_cli

tinigit commit -m "Initial commit"
```

**Checkpoint:**
```
[master (root-commit) 3f4a1c2] Initial commit
```

```powershell
# Verify HEAD now points to the commit
cat .tinigit\refs\heads\master
# Expected: <40-char commit SHA>
```

---

## Phase 5 — HEAD

**Objective:** Properly manage the `HEAD` file — a symbolic ref pointing to the current branch, or a raw SHA in detached HEAD mode.

**Status: 🔲 Not started**

### Checklist
- [ ] `read_head(repo)` — return `("ref", "refs/heads/master")` or `("sha", "<sha>")` depending on HEAD content
- [ ] `write_head(repo, target)` — write either `ref: <ref>` or a raw SHA
- [ ] `tinigit status` reports detached HEAD when HEAD contains a SHA directly

### Verify

#### Python scratch test

```python
# demo/scratch_head.py
import sys
sys.path.insert(0, "src")

from tinigit.repository import Repository
from tinigit import head  # once head.py exists (or methods added to repository.py)

repo = Repository.find(".")
kind, value = head.read_head(repo)
print("HEAD type :", kind)    # "ref" or "sha"
print("HEAD value:", value)   # "refs/heads/master" or a SHA
```

#### CLI scenario

```powershell
tinigit status
```

**Checkpoint (normal):**
```
On branch master
```

**Checkpoint (detached):**
```
HEAD detached at a1b2c3d
```

---

## Phase 6 — Branch

**Objective:** Create, list, and delete named branches. Each branch is a file under `.tinigit/refs/heads/` containing a commit SHA.

**Status: 🔲 Not started**

### Checklist
- [ ] `tinigit branch` — list all branches, mark current with `*`
- [ ] `tinigit branch <name>` — create a new branch pointing to the current commit
- [ ] `tinigit branch -d <name>` — delete a branch ref file

### Verify

#### CLI scenario

```powershell
tinigit branch
# * master

tinigit branch feature-x

tinigit branch
# * master
#   feature-x

tinigit branch -d feature-x

tinigit branch
# * master
```

---

## Phase 7 — Checkout

**Objective:** Restore the working directory to the state recorded by a given commit or branch tip, and update `HEAD`.

**Status: 🔲 Not started**

### Checklist
- [ ] Resolve ref or SHA → Commit → Tree
- [ ] Restore all files from the Tree to the working directory
- [ ] Update `HEAD` to the branch name (or enter detached HEAD mode for a raw SHA)
- [ ] `tinigit checkout <branch|sha>`

### Verify

#### CLI scenario

```powershell
# Commit once on master
echo "v1" > version.txt
tinigit hash-object version.txt
tinigit write-tree
tinigit commit -m "v1"

# Create branch and switch
tinigit branch v2-branch
tinigit checkout v2-branch

echo "v2" > version.txt
tinigit commit -m "v2"

# Switch back — version.txt should revert to "v1"
tinigit checkout master
cat version.txt
# Expected: v1
```

---

## Phase 8 — Log

**Objective:** Walk the commit chain from HEAD backwards and display the history.

**Status: 🔲 Not started**

### Checklist
- [ ] Follow `parent` links until a commit with no parent is reached
- [ ] `tinigit log` — print SHA, author, date, message per commit

### Verify

#### CLI scenario

```powershell
tinigit log
```

**Checkpoint:**
```
commit 3f4a1c2...
Author: Dev <dev@example.com>
Date:   ...

    Initial commit
```

---

## Phase 9 — Diff

**Objective:** Show which lines changed between two commit snapshots.

**Status: 🔲 Not started**

### Checklist
- [ ] Walk both Trees and identify added, removed, and modified files
- [ ] For changed files, compute a line-level diff
- [ ] `tinigit diff <sha1> <sha2>`

### Verify

#### CLI scenario

```powershell
tinigit diff <commit1-sha> <commit2-sha>
```

**Checkpoint:**
```
--- hello.txt
+++ hello.txt
- hello
+ hello tini-git
```

---

## Phase 10 — Merge

**Objective:** Combine two diverged branches using a three-way merge. Detect and mark conflicts.

**Status: 🔲 Not started**

### Checklist
- [ ] Find the common ancestor (merge base) by walking both commit chains
- [ ] Three-way merge each file: base + ours + theirs
- [ ] Mark conflicts with `<<<<<<<` / `=======` / `>>>>>>>` markers
- [ ] `tinigit merge <branch>`

---

## Phase 11 — Remote (push / pull)

**Objective:** Transfer objects and refs between two repositories (local simulation of a remote).

**Status: 🔲 Not started**

### Checklist
- [ ] `tinigit push <remote-path>` — copy missing objects, update remote refs
- [ ] `tinigit pull <remote-path>` — fetch missing objects, fast-forward local refs

---

## Phase 12 — Garbage Collection

**Objective:** Find and delete objects that no longer have any ref pointing to them.

**Status: 🔲 Not started**

### Checklist
- [ ] Walk all refs to collect the set of reachable SHAs (commits → trees → blobs)
- [ ] Delete object files whose SHA is not in the reachable set
- [ ] `tinigit gc` — report how many objects were removed

---

## Phase 13 — Packfile

**Objective:** Pack loose objects into a single `.pack` + `.idx` file to reduce storage overhead and speed up I/O.

**Status: 🔲 Not started**

### Checklist
- [ ] Implement packfile write: collect all loose objects, compress together with delta encoding
- [ ] Implement packfile read + index lookup
- [ ] `tinigit gc` (extended) — pack after removing unreachable objects

---

## Phase 14 — Performance Optimization

**Objective:** Profile hot paths and optimize for large repositories.

**Status: 🔲 Not started**

### Checklist
- [ ] Benchmark read/write on a repo with thousands of objects
- [ ] Introduce a flat-file index to avoid repeated tree walks
- [ ] Add in-memory object cache for repeated `read_object` calls