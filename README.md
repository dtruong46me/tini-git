# tini-git

A tiny, educational Git implementation built from scratch in Python. The goal
of this project is to reconstruct the core internals of Git — its object
model, data structures, and mechanics — phase by phase, from first
principles.

> **This is a learning project.** Each phase introduces one real Git concept,
> implemented just enough to understand how it truly works under the hood.
> See [docs/PRD.md](docs/PRD.md) for scope and goals,
> [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the core model, and
> [docs/PLAN.md](docs/PLAN.md) for the phase-by-phase roadmap.

### Naming: `tini-git` vs `tinigit`

The **repository/project** is named `tini-git` (hyphen). The **installed CLI
command and Python package** are named `tinigit` (no hyphen) — Python module
names can't contain hyphens, so `import tini-git` isn't valid. This mirrors
common practice (e.g. `scikit-learn` → `import sklearn`). Everywhere below —
commands, `pyproject.toml`, `src/tinigit/` — `tinigit` is intentional, not a
typo.

---

## Installation

This project is packaged as a standard Python package via `pyproject.toml`.

**Recommended: use a dedicated virtual environment, not your base environment.**

```bash
# Create and activate an environment
conda create -n myenv python=3.11
conda activate myenv

# Install in editable (development) mode from the project root
pip install -e .

# Verify
pip show tinigit
```

Once installed, the `tinigit` CLI command is available anywhere in your
terminal.

---

## Usage

`tinigit -h` always reflects exactly what's implemented right now:

```
$ tinigit -h
usage: tinigit [-h] {init} ...

tini-git: A tiny git implementation

positional arguments:
  {init}
    init      Initialize a new, empty repository.

options:
  -h, --help  show this help message and exit
```

```bash
# Initialize a new repository in the current directory
tinigit init

# Initialize at a specific path
tinigit init path/to/project
```

**Coming up next** (see [docs/PLAN.md](docs/PLAN.md) for the full roadmap and
status of each):

| Command | Purpose |
|---|---|
| `tinigit hash-object` / `cat-file` | Store & read blob objects |
| `tinigit commit -m "..."` | Snapshot the working directory |
| `tinigit status` / `log` | Inspect current state & history |
| `tinigit branch` | Create / list / delete branches |
| `tinigit checkout` / `checkout -b` | Switch branches, restore snapshots |
| `tinigit diff` / `merge` | Compare and combine branches |

---

## How the CLI Works

The `tinigit` command is registered via Python's **entry-points** mechanism
in `pyproject.toml`:

```toml
[project.scripts]
tinigit = "tinigit.cli:main"
```

`pip install -e .` reads this declaration and creates a `tinigit` executable
that calls the `main()` function in `src/tinigit/cli.py`. This is the
standard way to ship a Python CLI tool — no shell scripts needed.

---

## Project Structure

```
tini-git/
├── src/tinigit/     # Package source — one module per core Git concept
│                     #   (repository.py today; objects.py, tree.py, commit.py,
│                     #    refs.py, ... as the roadmap in docs/PLAN.md progresses)
├── tests/           # pytest regression tests
├── demo/            # throwaway scratch scripts, one per phase (see docs/PLAN.md)
├── docs/            # PRD, architecture, roadmap & publishing guides
└── pyproject.toml   # package metadata & the `tinigit` CLI entry point
```

This is a snapshot of the layout, not an exhaustive file list — it will grow
as new phases add modules. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
for how the pieces relate to each other conceptually.

---

## Running Tests

Two layers — see [docs/PLAN.md § How to verify a phase](docs/PLAN.md#how-to-verify-a-phase)
for the full pattern:

```bash
# Scratch scripts (no framework, just run and read the output)
python demo/scratch_repository.py

# Formal regression tests
pip install pytest
pytest -v tests/
```

---

## Documentation

- [PRD — scope & goals](docs/PRD.md) — why this project exists, who it's for, what's explicitly out of scope
- [Architecture — the object model](docs/ARCHITECTURE.md) — blob, tree, commit, refs, HEAD, and how every command builds on them
- [Spec](docs/SPEC.md) — exact on-disk formats and CLI argument specs
- [Development Roadmap](docs/PLAN.md) — phase-by-phase checklist, status & how to verify each phase
- [Modules](docs/modules/) — Vietnamese, per-module deep dives explaining each source file's design decisions
- [Publishing to PyPI](docs/PUBLISHING.md) — release process

---

## License

[MIT](LICENSE)
