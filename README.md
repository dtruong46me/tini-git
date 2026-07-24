# tini-git

A tiny, educational Git implementation built from scratch in Python. The goal of this project is to reconstruct the core internals of Git — its object model, data structures, and mechanics — phase by phase, from first principles.

> **This is a learning project.** Each phase introduces one real Git concept, implemented just enough to understand how it truly works under the hood.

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

Once installed, the `tinigit` CLI command is available anywhere in your terminal.

---

## Usage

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

---

## How the CLI Works

The `tinigit` command is registered via Python's **entry-points** mechanism in `pyproject.toml`:

```toml
[project.scripts]
tinigit = "tinigit.cli:main"
```

`pip install -e .` reads this declaration and creates a `tinigit` executable that calls the `main()` function in `src/tinigit/cli.py`. This is the standard way to ship a Python CLI tool — no shell scripts needed.

---

## Project Structure

```
tini-git/
├── src/tinigit/
│   ├── __init__.py
│   ├── cli.py            # Argument parsing & subcommand dispatch
│   └── repository.py     # Repository class: init, find, path helpers
├── tests/
│   └── test_repository.py
├── docs/
│   ├── plan.md           # Development roadmap & phase checklists
│   └── testing.md        # Testing guide
└── pyproject.toml
```

---

## Running Tests

```bash
pip install pytest

# Run all tests
pytest tests/

# Verbose output
pytest -v tests/
```

---

## Documentation

- [Development Roadmap & Checklists](docs/plan.md)
- [Testing Guide](docs/testing.md)

---

## License

[MIT](LICENSE)