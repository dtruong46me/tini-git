# SPEC — Technical Specification

The authoritative reference for exact on-disk formats and CLI argument specs.
[ARCHITECTURE.md](ARCHITECTURE.md) explains *why* these formats exist; this
page defines them precisely enough to implement or cross-check against real
Git. Entries are marked **Implemented** or **Planned** — see [PLAN.md](PLAN.md)
for current phase status.

## 1. Repository layout

**Implemented** (`Repository.init`, `src/tinigit/repository.py`).

```
<worktree>/.tinigit/
├── HEAD              # symbolic ref or raw SHA — see §4
├── objects/           # content-addressed store — see §2
│   └── <2-char>/<38-char>
└── refs/
    └── heads/          # one file per branch, each containing a commit SHA
```

- `Repository(worktree)` stores `worktree` as `os.path.abspath(worktree)`;
  `gitdir = worktree/.tinigit`.
- `Repository.init(path)` raises if `.tinigit` already exists at that path.
- `Repository.find(path)` walks up from `path` looking for a `.tinigit`
  directory (not file); raises at the filesystem root if none is found.

## 2. Object format (blob / tree / commit)

**Planned — Phase 2 ([PLAN.md](PLAN.md#phase-2--hash-object--blob)).**

All three object types share one on-disk encoding:

```
zlib.compress(f"{obj_type} {len(data)}\0".encode() + data)
```

- `obj_type` is one of `blob`, `tree`, `commit`.
- The SHA-1 used as the object's address is computed over the
  **uncompressed** `header + data` bytes, before `zlib.compress`.
- Stored at `objects/<sha[:2]>/<sha[2:]>`. The directory split avoids one
  directory holding millions of entries.
- This matches real Git's loose-object format exactly, which is what makes
  cross-checking against `git hash-object` / `git cat-file` meaningful.

```
hash_object(data: bytes, obj_type: str) -> str        # sha, no I/O
write_object(repo, data: bytes, obj_type: str) -> str  # writes to disk, returns sha
read_object(repo, sha: str) -> tuple[str, bytes]       # (obj_type, data)
```

## 3. Tree entry format

**Planned — Phase 3 ([PLAN.md](PLAN.md#phase-3--tree)).**

A tree object's `data` (before the header in §2) is a concatenation of
entries, one per directory item, in name-sorted order:

```
<mode> <name>\0<20-byte raw SHA-1 digest>
```

- `mode` is a text octal string: `100644` (regular file), `100755`
  (executable file), `40000` (subdirectory/tree). No other modes are in
  scope (see [PRD.md § Non-goals](PRD.md#non-goals)).
- `name` is the entry's filename or directory name — no path separators.
- The SHA is stored as **20 raw bytes**, not 40 hex characters — this is
  the one place the binary format differs from the hex SHAs used
  everywhere else (`refs/*`, `HEAD`, CLI output).

```
write_tree(repo, path: str) -> str                          # sha, recursive
read_tree(repo, sha: str) -> list[tuple[str, str, str]]      # [(mode, name, sha), ...]
```

## 4. Commit format

**Planned — Phase 4 ([PLAN.md](PLAN.md#phase-4--commit)).**

A commit object's `data` is UTF-8 text:

```
tree <40-hex-char sha>
parent <40-hex-char sha>          # omitted entirely for the first commit
author <name> <email> <unix-timestamp> <tz-offset>
committer <name> <email> <unix-timestamp> <tz-offset>

<message, may be multiple lines>
```

- Exactly one blank line separates headers from the message.
- `parent` may repeat (merge commits, Phase 10) — one line per parent.

```
write_commit(repo, tree_sha, parent_sha, author, message) -> str   # sha
read_commit(repo, sha: str) -> dict
```

## 5. Refs and HEAD

**`HEAD` format — planned formalization in Phase 5, file already created by
`Repository.init` today.**

`.tinigit/HEAD` is exactly one of:

```
ref: refs/heads/<branch-name>\n     # normal — HEAD tracks a branch
<40-hex-char sha>\n                 # detached — HEAD points at a commit directly
```

`.tinigit/refs/heads/<name>` contains exactly one 40-hex-char commit SHA
followed by a newline. Creating/deleting a branch is creating/deleting this
file — there is no other branch metadata.

## 6. CLI commands

Argument specs for every command, current and planned. Exit code `0` on
success, `1` on error (message on stderr) for all commands.

| Command | Args | Status | Behavior |
|---|---|---|---|
| `tinigit init [path]` | `path` optional, default `.` | Implemented | Create `.tinigit/` at `path`; error if it already exists |
| `tinigit hash-object <file>` | `file` required | Planned (Phase 2) | Write `file`'s content as a blob; print its SHA |
| `tinigit cat-file -p <sha>` | `sha` required | Planned (Phase 2) | Print the decoded content of object `sha` |
| `tinigit write-tree` | none | Planned (Phase 3) | Snapshot the working directory as a tree; print its SHA |
| `tinigit ls-tree <sha>` | `sha` required | Planned (Phase 3) | Print `<mode> <type> <sha>\t<name>` per entry |
| `tinigit commit -m <message>` | `-m/--message` required | Planned (Phase 4) | Write tree + commit, update current branch ref |
| `tinigit status` | none | Planned (Phase 1 cleanup / 5) | Print current branch, or `HEAD detached at <sha>` |
| `tinigit branch [name] [-d name]` | `name` optional | Planned (Phase 6) | No args: list branches, `*` marks current. With `name`: create. `-d name`: delete |
| `tinigit checkout <branch\|sha>` / `checkout -b <name>` | see left | Planned (Phase 7) | Restore working directory from target commit's tree, update `HEAD`. `-b` creates the branch first |
| `tinigit log` | none | Planned (Phase 8) | Print commit, author, date, message per commit, walking `parent` from `HEAD` |
| `tinigit diff <sha1> <sha2>` | both required | Planned (Phase 9) | Print unified-style diff between two tree snapshots |
| `tinigit merge <branch>` | `branch` required | Planned (Phase 10) | Three-way merge current branch with `branch`; conflict markers on conflict |
| `tinigit push <remote-path>` / `pull <remote-path>` | `remote-path` required | Planned (Phase 11) | Copy missing objects and update refs between two local repos |
| `tinigit gc` | none | Planned (Phase 12) | Delete objects unreachable from any ref; report count removed |
