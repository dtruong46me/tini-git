# tini-git

A tiny, educational Git implementation written from scratch in Python — no
dependencies, no magic. The point is not to replace `git`, but to rebuild its
core internals until every byte on disk makes sense.

> The documentation in [docs/](docs/) is a **16-chapter course** (in
> Vietnamese). Each chapter introduces one Git concept, implements it, and
> cross-checks the result against real `git` byte for byte.
> Start here: **[docs/MUC-LUC.md](docs/MUC-LUC.md)**.

**Naming**: the project is `tini-git`, the package and CLI command are
`tinigit` — Python module names can't contain hyphens (same idea as
`scikit-learn` → `import sklearn`).

---

## Installation

```bash
# Use a dedicated environment, not your base one
conda create -n tinigit python=3.11 && conda activate tinigit

# Editable install from the project root
pip install -e .
```

The `tinigit` command is then available anywhere in your terminal.

---

## Usage

`tinigit -h` always reflects exactly what is wired into the CLI:

```
$ tinigit -h
usage: tinigit [-h] {init,hash-object,cat-file} ...

tini-git: A tiny git implementation

positional arguments:
  {init,hash-object,cat-file}
    init                Initialize a new, empty repository.
    hash-object         Store a file's content as a blob and print its SHA.
    cat-file            Print the decoded content of an object.

options:
  -h, --help            show this help message and exit
```

```bash
tinigit init                    # create .tinigit/ here
tinigit hash-object hello.txt   # -> ce013625030ba8dba906f756967f9e9ca394464a
tinigit cat-file -p ce013625    # print it back
```

That SHA is not an invention — `git hash-object hello.txt` prints the same
thing. Matching real Git is the acceptance criterion throughout the course.

---

## Tests

```bash
pip install pytest
pytest -v tests/
```

---

## Documentation

| | |
|---|---|
| [Mục lục](docs/MUC-LUC.md) | Course map, principles, scope |
| [Chương 0](docs/00-bat-dau.md) – [1](docs/01-mo-hinh-object.md) | Setup; Git's object model, by dissecting a real `.git` |
| [Chương 2](docs/02-repository.md) – [5](docs/05-commit.md) | The object store: repository, blob, tree, commit |
| [Chương 6](docs/06-head-va-refs.md) – [8](docs/08-checkout.md) | Pointers: HEAD & refs, branch, checkout |
| [Chương 9](docs/09-log.md) – [11](docs/11-merge.md) | Reading history: log, diff, merge |
| [Chương 12](docs/12-remote.md) – [15](docs/15-hieu-nang.md) | Remote, GC, packfile, performance |
| [Phụ lục A](docs/phu-luc-a-dac-ta.md) · [B](docs/phu-luc-b-doi-chieu-git.md) · [C](docs/phu-luc-c-xuat-ban.md) | On-disk spec · verifying against real `git` · publishing to PyPI |

---

## License

[MIT](LICENSE)
