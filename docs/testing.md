# Testing Approach

This project verifies code in two complementary, lightweight ways — no pytest
required to move a phase forward:

1. **Python scratch test** — a small `.py` file you run directly
   (`python demo/scratch_x.py`) and read the printed output. No assertions,
   no framework: call the function, print the result, look at it.
2. **CLI scenario** — a sequence of shell commands that simulate real usage.
   Create a throwaway repo, run `tinigit` commands inside it, and check the
   output/files by eye.

Every phase in [plan.md](plan.md) is verified this way. Add a formal `pytest`
regression test afterward, once a behavior is stable and you want it locked
in — never as a prerequisite to continue.

---

## 1. Python scratch test

Put the file under `demo/` and import from `src/` without installing:

```python
# demo/scratch_repository.py — throwaway experiment, run and read the output
import sys
sys.path.insert(0, "src")   # so Python finds tinigit without pip install

from tinigit.repository import Repository

repo = Repository.init("demo/test_repo")
print("worktree:", repo.worktree)
print("gitdir  :", repo.gitdir)
print("HEAD    :", open(repo.gitdir_path("HEAD")).read())
```

Run it:

```bash
python demo/scratch_repository.py
```

Output looks right → move on. It throws or prints garbage → debug there
before writing any CLI code.

> Delete and recreate the target repo dir between runs, otherwise `init` will
> fail with "already exists".

Naming convention: one scratch file per phase, matching the phase's main
module — `scratch_repository.py`, `scratch_objects.py`, `scratch_tree.py`,
etc. These are throwaway; never import them from the `tinigit` package.

## 2. CLI scenario

Each phase that adds a command gets a short terminal walkthrough: setup,
action, expected checkpoint.

```powershell
# setup
mkdir demo\my_test; cd demo\my_test

# action
tinigit init

# checkpoint — what you should see
Initialized empty tini-git repository in ...\my_test\.tinigit
```

Run it line by line. Checkpoint matches → the command works. For commands
with a real-Git equivalent (e.g. `hash-object`), cross-check against `git`
directly — the two SHAs must be identical, since both follow the same
content-addressable format (see [architecture.md](architecture.md)).

## 3. Formal pytest (optional, for regression)

`tests/test_repository.py` covers the `init` / `find` happy paths this way:

```bash
pip install pytest
pytest -v tests/
```

Tests use `tmp_path` (an auto-cleaned per-test temp directory) so they never
touch real files outside the test run.
