# Testing Guide

`tini-git` uses `pytest` as its testing framework. All tests run in isolated temporary directories provided by pytest fixtures — no `.tinigit/` folders are ever created in your actual project tree.

---

## Setup

```bash
pip install pytest
```

---

## Running Tests

From the project root (where `pyproject.toml` lives):

```bash
# Run all tests
pytest tests/

# Verbose output — shows each test name and pass/fail status
pytest -v tests/
```

---

## Test Structure

Tests live in the `tests/` directory. Each file covers one module:

| Test file | Module under test |
|---|---|
| `tests/test_repository.py` | `tinigit.repository` |
| `tests/test_objects.py` *(Phase 2)* | `tinigit.objects` |

### Key conventions

- **`tmp_path` fixture**: pytest automatically provides a fresh, empty temporary directory for each test and cleans it up afterwards. Always use `tmp_path` when you need to create files or initialize repos — never use hardcoded paths.
- **`assert` statements**: tests fail when an assertion is false. For example, `assert os.path.exists(repo.gitdir)` confirms `.tinigit/` was actually created.
- **`pytest.raises(Exception, match=...)`**: use this to assert that a specific exception is raised with the expected message.

---

## Writing New Tests

When you implement a new feature (e.g. `hash-object`):

1. Create `tests/test_<module>.py` if it doesn't exist yet.
2. Name each test function starting with `test_` (e.g. `test_hash_same_content_twice`).
3. Use `tmp_path` to set up any files or repos the test needs.
4. Write assertions that verify both the happy path *and* error cases.
5. Run `pytest -v tests/` to confirm all existing tests still pass.

### Example

```python
def test_init_repository(tmp_path):
    repo_dir = tmp_path / "my_repo"
    repo_dir.mkdir()

    repo = Repository.init(str(repo_dir))

    assert os.path.isdir(repo.gitdir)
    assert os.path.exists(repo.gitdir_path("objects"))
    assert os.path.exists(repo.gitdir_path("refs", "heads"))

    with open(repo.gitdir_path("HEAD")) as f:
        assert f.read() == "ref: refs/heads/master\n"
```
