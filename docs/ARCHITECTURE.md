# Architecture — The Object Model

Everything `tinigit` (and real Git) does is a read or a write against four
primitives: **blob**, **tree**, **commit**, and **refs/HEAD**. Every command in
the [roadmap](PLAN.md) — `commit`, `branch`, `checkout`, `log`, `diff`,
`merge`... — is just a different way of creating, walking, or repointing these
same four things. There is no other hidden state. If you understand this
page, you understand what the rest of the project is building toward.

This page explains the model conceptually — *why* it works this way. For the
exact byte-level formats and CLI argument specs, see [SPEC.md](SPEC.md).

---

## 1. Content-addressable storage: blobs

Git never stores a file by its name. It stores raw bytes under a path derived
from the **SHA-1 hash of the content itself**:

```
.tinigit/objects/<first 2 hex chars>/<remaining 38 hex chars>
```

This is called **content-addressable storage (CAS)**: the address *is* the
hash of what's stored there. Two consequences fall out of this directly:

- **Deduplication is automatic.** If two files (or two versions of the same
  file, in different commits) have identical content, they hash to the same
  SHA and are stored once.
- **Integrity is free.** You can always re-hash an object's content and
  confirm it matches its filename — corruption is detectable.

A **blob** is the object type for file content: just bytes, no filename, no
permissions. The name and mode live one level up, in the tree.

## 2. Tree — a directory snapshot

A **tree** object represents one directory. It's an ordered list of entries,
each one of:

```
<mode> <name> -> <sha of a blob (file) or another tree (subdirectory)>
```

Trees are recursive: a project's root tree points to blobs for files and to
other trees for subdirectories, all the way down. A single tree SHA is enough
to fully describe the state of an entire working directory at one point in
time.

## 3. Commit — a snapshot with history

A **commit** object ties a tree snapshot to a point in history:

```
tree <sha>            # root tree = the full directory snapshot
parent <sha>          # previous commit (omitted for the first commit)
author ...
committer ...

<commit message>
```

Because each commit records its parent's SHA, commits form a chain (a DAG,
once branching/merging exist). Walking `parent` links backward from any
commit *is* `tinigit log`.

## 4. Refs and HEAD — named pointers

Objects (blobs, trees, commits) are immutable — once written, a SHA always
means the same content. Something mutable has to point at "the latest
commit" for a branch. That's a **ref**: a plain text file containing a commit
SHA.

```
.tinigit/refs/heads/master   -->  contains: 3f4a1c2...   (a commit SHA)
```

Creating a branch = creating a new file under `refs/heads/`. Committing on a
branch = overwriting that file with the new commit's SHA. Deleting a branch =
deleting the file. No other bookkeeping exists.

**HEAD** answers "which branch (or commit) am I currently on?" It's a single
file, `.tinigit/HEAD`, in one of two forms:

```
ref: refs/heads/master     # normal: HEAD points at a branch, which points at a commit
3f4a1c2...                 # detached: HEAD points directly at a commit
```

`tinigit checkout <branch>` rewrites `HEAD` to point at that branch's ref (and
restores the working directory from that branch's commit's tree). `tinigit
checkout <sha>` writes the SHA directly into `HEAD` — detached HEAD mode.

## 5. How it all connects

```
HEAD ──ref──▶ refs/heads/master ──▶ commit ──tree──▶ tree ──┬──▶ blob (file A)
                                       │                     └──▶ tree (subdir)
                                       │                            └──▶ blob (file B)
                                       ▼
                                     parent commit ──tree──▶ ...
```

- `.tinigit/objects/` stores blobs, trees, and commits — all content-addressed,
  all immutable.
- `.tinigit/refs/heads/` stores branches — mutable pointers into that object
  store.
- `.tinigit/HEAD` stores which ref (or commit) is currently checked out.

Every future command is one of: **write a new object**, **read an existing
object by walking these links**, or **repoint a ref / HEAD**. `git commit`
writes a tree + a commit and repoints a ref. `git checkout` repoints HEAD and
reads a tree back onto disk. `git log` just walks `parent` links and prints.
`git merge` reads two commit chains, finds a common ancestor, and writes a new
commit with two parents. Nothing outside this model is needed.

See [PLAN.md](PLAN.md) for the phase-by-phase order these pieces get built in.
