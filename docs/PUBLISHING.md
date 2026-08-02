# Publishing to PyPI

`tinigit` is **not yet published** on PyPI. Right now, `pyproject.toml` only
lets people install it *from source on their own machine* via
`pip install -e .`. To let anyone run `pip install tinigit`, the package has
to be built and uploaded. This is a one-time setup + a repeatable release
process.

## 1. Package metadata

`pyproject.toml` already declares `readme`, `classifiers`, and
`[project.urls]` for the PyPI project page. The one thing still left as a
placeholder is the real author name/email:

```toml
[project]
authors = [
    { name = "Your Name", email = "your.email@example.com" },  # TODO
]
```

Fill that in before the first real release — PyPI shows it on the project
page and it can't be changed after a version is uploaded.

## 2. Create accounts

You need an account on both:

- **TestPyPI** (https://test.pypi.org/) — for dry runs, to check the
  rendered page and confirm the install works before it's public.
- **PyPI** (https://pypi.org/) — the real thing.

In each account's *Account Settings*, generate an **API token** — this is
used as the upload password, not your account password.

## 3. Install build tooling

```bash
pip install --upgrade build twine
```

- `build` — packages the source into distributable archives.
- `twine` — uploads those archives to PyPI/TestPyPI.

## 4. Build

From the project root (where `pyproject.toml` lives):

```bash
python -m build
```

This creates `dist/` with two files:

- `*.tar.gz` — source distribution (sdist)
- `*.whl` — built wheel (what `pip` prefers, installs faster)

## 5. Upload to TestPyPI first

```bash
python -m twine upload --repository testpypi dist/*
```

When prompted:
- username: `__token__`
- password: the TestPyPI API token from step 2

Verify the install works from a clean environment:

```bash
pip install --index-url https://test.pypi.org/simple/ tinigit
```

## 6. Publish to PyPI

Once the TestPyPI install checks out:

```bash
python -m twine upload dist/*
```

From that point on, anyone can run:

```bash
pip install tinigit
```

## 7. Releasing a new version later

PyPI rejects re-uploading the same version number. For every release after
the first:

1. Bump `version` in `pyproject.toml` (`pyproject.toml` → `[project] version`).
2. Delete the old `dist/` and rebuild: `python -m build`.
3. Repeat steps 5–6.
