# tini-git — Testing Approach

This project uses two complementary ways to verify code at every phase:

1. **Python scratch test** — a small `.py` file you run directly (`python scratch.py`) and read the printed output. No pytest, no assertions. Just call the function, print the result, look at it.
2. **CLI scenario** — a sequence of shell commands that simulate real-world usage. You create a demo directory, run `tinigit` commands inside it, and verify the output visually.

Use pytest only if you want to add regression guards after a feature is stable. It is never required to move to the next phase.

---

## Scratch test pattern

Create a file anywhere (e.g. `demo/scratch.py`) and run it with `python demo/scratch.py`.

```python
# demo/scratch.py  — throw-away experiment, run and read output

import sys
sys.path.insert(0, "src")   # so Python finds tinigit without pip install

from tinigit.repository import Repository

repo = Repository.init("demo/test_repo")
print("worktree:", repo.worktree)
print("gitdir  :", repo.gitdir)
print("HEAD    :", open(repo.gitdir_path("HEAD")).read())
```

Run it:
```
python demo/scratch.py
```

If the output looks right → move on. If it throws or prints garbage → debug there.

> **Tip:** delete and recreate `demo/test_repo` between runs so `init` doesn't fail with "already exists".

---

## CLI scenario pattern

Each phase that adds a command gets a concrete terminal scenario. The format is:

```
# setup
mkdir demo\my_test && cd demo\my_test

# action
tinigit init

# checkpoint — what you should see
Initialized empty tini-git repository in ...\my_test\.tinigit
```

Run each line one by one in your terminal. If the checkpoint matches → the command works.

---

## Where to put scratch files

Put all scratch/experiment files in `demo/`. They are for you only — never import them from the main package.

```
demo/
├── scratch_repository.py    # Phase 1 experiments
├── scratch_objects.py       # Phase 2 experiments
└── ...
```

---

## Formal pytest (optional, for regression)

If you want to lock in a behaviour so it can't silently break later, add it to `tests/`. The existing tests in `tests/test_repository.py` cover the core `init` / `find` happy paths.

```bash
pytest -v tests/
```

Pytest tests use `tmp_path` (auto-cleaned temp directory per test) so they never touch your real files.
