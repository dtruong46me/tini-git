# Chương 0 — Bắt đầu: dựng sân chơi

> **Mục tiêu**: có một package `tinigit` import được, một lệnh `tinigit` gõ
> được trong terminal, và một bộ test chạy được — trước khi ghi byte đầu
> tiên xuống đĩa.
>
> **Thời lượng**: ~45 phút
> **Bạn sẽ tạo**: `pyproject.toml`, `src/tinigit/`, `tests/`, `demo/`

---

## 0.1. Trước hết: một lời hứa

Chương này không có Git, không có SHA-1. Nhưng đừng bỏ qua.

Lý do đơn giản: trong 15 chương tới bạn sẽ liên tục hỏi *"code mình đúng
chưa?"*. Với dự án này, câu trả lời đến từ đúng hai nguồn — **so sánh với
`git` thật** và **test**. Nếu bây giờ bạn không dựng sẵn đường ray cho hai
thứ đó, mỗi lần nghi ngờ bạn sẽ mất nửa tiếng ngồi `print()` và đoán.

Dành 45 phút bây giờ để tiết kiệm 20 giờ về sau.

---

## 0.2. Cài môi trường

Yêu cầu:

- **Python ≥ 3.8** (khoá học dùng `tuple[str, ...]` kiểu mới, nên 3.9+ thì
  thoải mái hơn).
- **`git` thật đã cài sẵn** — không phải để dùng, mà để **đối chiếu**. Đây
  là công cụ kiểm chứng chính của cả khoá.

```bash
cd tini-git

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

python -V                        # kiểm tra: Python 3.8+
git --version                    # phải có
```

### Vì sao dùng virtualenv riêng?

Bạn sắp cài một package tên `tinigit` bằng `pip install -e .`. Nếu cài vào
môi trường base/hệ thống, đến lúc muốn xoá đi làm lại sẽ rất phiền. `.venv`
là một thư mục — xoá là sạch.

---

## 0.3. Cấu trúc kho mã

Ta dùng **src-layout**: mã nguồn nằm trong `src/`, tách khỏi test và tài liệu.

```
tini-git/
├── pyproject.toml
├── README.md
├── docs/                    # chính là khoá học bạn đang đọc
├── src/
│   └── tinigit/
│       ├── __init__.py
│       ├── cli.py           # điểm vào của lệnh `tinigit`
│       └── repository.py    # Chương 2
├── tests/                   # pytest — chốt hành vi đã ổn định
└── demo/                    # script nháp, một file mỗi chương
```

Mỗi chương sau sẽ thêm **đúng một module** vào `src/tinigit/`:
`objects.py` (Ch.3), `tree.py` (Ch.4), `commit.py` (Ch.5), `refs.py` (Ch.6)...
Một khái niệm Git — một file.

**Lưu ý — Vì sao `src/` chứ không để `tinigit/` ở gốc?**
Nếu package nằm ngay ở gốc, khi bạn chạy `pytest` từ thư mục gốc, Python sẽ
import package từ thư mục hiện tại — kể cả khi bạn **chưa cài** nó. Kết quả:
test xanh trên máy bạn, đỏ ở mọi nơi khác. Với src-layout, cách duy nhất để
import được là cài thật (`pip install -e .`), nên test luôn kiểm tra đúng thứ
mà người khác sẽ nhận được.

Tạo khung:

```bash
mkdir -p src/tinigit tests demo
touch src/tinigit/__init__.py
```

---

## 0.4. `pyproject.toml`

```toml
[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

[project]
name = "tinigit"
version = "0.1.0"
description = "A tiny, educational git implementation built from scratch in Python"
readme = "README.md"
requires-python = ">=3.8"
license = { text = "MIT" }
dependencies = []

[project.scripts]
tinigit = "tinigit.cli:main"
```

Cài:

```bash
pip install -e .
```

### Ba điều đáng chú ý trong file này

**1. `dependencies = []` — không một thư viện ngoài nào.**

Đây là ràng buộc đạo đức của dự án. Mọi thứ ta cần đều nằm trong thư viện
chuẩn của Python:

| Việc | Module chuẩn |
|---|---|
| Băm SHA-1 | `hashlib` |
| Nén object | `zlib` |
| Đường dẫn, thư mục | `os`, `os.path` |
| Phân tích đối số dòng lệnh | `argparse` |
| So sánh văn bản (Chương 10) | `difflib` |

Nếu có lúc bạn thấy mình sắp `pip install` một thứ gì đó để "cho nhanh", hãy
dừng lại — gần như chắc chắn bạn đang định bỏ qua đúng phần đáng học nhất.

**2. `[project.scripts]` — chỗ lệnh `tinigit` ra đời.**

```toml
tinigit = "tinigit.cli:main"
```

Dòng này nói với `pip`: *"hãy tạo một chương trình thực thi tên `tinigit`,
khi chạy thì gọi hàm `main()` trong module `tinigit.cli`"*. `pip install -e .`
đọc khai báo đó và sinh ra một file thực thi trong `.venv/bin/`. Không cần
shell script, không cần `chmod +x`. Đây là cách chuẩn để ship một CLI Python.

**3. Tên `tinigit` (không gạch nối) là cố ý.**

| Thứ | Tên |
|---|---|
| Kho mã / dự án | `tini-git` |
| Package Python & lệnh CLI | `tinigit` |

Python không cho phép gạch nối trong tên module (`import tini-git` là lỗi cú
pháp). Cùng kiểu với `scikit-learn` → `import sklearn`. Thấy `tinigit` ở đâu
thì đó là chủ ý, không phải lỗi gõ.

---

## 0.5. Viên gạch đầu tiên: `cli.py`

`src/tinigit/cli.py`:

```python
import argparse
import sys


def main():
    parser = argparse.ArgumentParser(description="tini-git: A tiny git implementation")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # init command
    init_parser = subparsers.add_parser("init", help="Initialize a new, empty repository.")
    init_parser.add_argument("path", nargs="?", default=".", help="Where to create the repository.")

    args = parser.parse_args()

    if args.command == "init":
        print(f"TODO: init at {args.path}")


if __name__ == "__main__":
    main()
```

Kiểm tra:

```bash
$ tinigit -h
usage: tinigit [-h] {init} ...

tini-git: A tiny git implementation

positional arguments:
  {init}
    init      Initialize a new, empty repository.

options:
  -h, --help  show this help message and exit
```

Nếu dòng này chạy được, bạn đã có một công cụ dòng lệnh. Nó chưa làm được
gì, nhưng nó tồn tại.

**Lưu ý — `tinigit -h` là tài liệu sống của dự án.** Mỗi chương thêm một
`subparsers.add_parser(...)`, và output của `-h` luôn phản ánh **đúng những
gì đã cài đặt xong**. Đừng thêm parser cho lệnh chưa viết.

### Chạy mà không cần cài

Đôi khi bạn muốn thử nhanh mà không `pip install`:

```bash
python -m tinigit.cli -h                  # nếu đã cài
PYTHONPATH=src python -m tinigit.cli -h   # nếu chưa cài
```

---

## 0.6. Bộ test đầu tiên

```bash
pip install pytest
```

`tests/test_ch00_setup.py`:

```python
import subprocess
import sys


def test_package_imports():
    import tinigit
    assert tinigit is not None


def test_cli_help_runs():
    out = subprocess.run(
        [sys.executable, "-m", "tinigit.cli", "-h"],
        capture_output=True, text=True,
    )
    assert out.returncode == 0
    assert "init" in out.stdout
```

```bash
$ pytest -v tests/
2 passed
```

### Quy ước đặt tên test

Mỗi chương một file: `tests/test_ch02_repository.py`,
`tests/test_ch03_objects.py`, ...

Nhờ vậy bạn luôn chạy được đúng phần đang làm:

```bash
pytest -v tests/test_ch03_objects.py
pytest -v tests/test_ch03_objects.py::test_hash_matches_real_git   # một test
```

và luôn chạy được **toàn bộ** để chắc chắn chương mới không phá vỡ chương cũ:

```bash
pytest -v tests/
```

---

## 0.7. Hai lớp kiểm chứng

Đây là quy ước làm việc quan trọng nhất của khoá học. **Test không phải điều
kiện để đi tiếp** — hai thứ dưới đây mới là.

### Lớp 1 — Script nháp trong `demo/`

Một file `.py` dùng một lần, không import bởi package, không có assertion.
Nó chỉ gọi hàm mới viết và **in kết quả ra cho bạn nhìn**.

`demo/scratch_objects.py`:

```python
import sys
sys.path.insert(0, "src")          # chạy được ngay cả khi chưa pip install

from tinigit.repository import Repository
from tinigit import objects

repo = Repository.find(".")
sha = objects.hash_object(b"hello\n", "blob")
print("sha:", sha)
```

```bash
python demo/scratch_objects.py
```

Vì sao lại cần thứ "nghiệp dư" này khi đã có pytest? Vì ở giai đoạn đang mò
mẫm, bạn **chưa biết kết quả đúng là gì** để mà assert. Bạn cần nhìn thấy nó
trước đã. Assertion đến sau, khi đã biết mình muốn gì.

Các file trong `demo/` là đồ bỏ đi. Đừng chăm chút, đừng refactor.

### Lớp 2 — Kịch bản CLI, đối chiếu với `git` thật

Tạo một thư mục rác, chạy lệnh mới viết, **nhìn bằng mắt**:

```bash
mkdir /tmp/thu && cd /tmp/thu
tinigit init
find .tinigit -type f
cat .tinigit/HEAD
```

Và với mọi lệnh có bản đối ứng trong Git thật, so trực tiếp:

```bash
echo "hello" > a.txt

git init -q
git hash-object a.txt        # ce013625030ba8dba906f756967f9e9ca394464a
tinigit hash-object a.txt    # PHẢI ra đúng chuỗi trên
```

Đây là điểm mấu chốt của cả khoá học: **định dạng trên đĩa của `tinigit`
được thiết kế để trùng khít với Git thật**, nên bạn luôn có sẵn một "đáp án"
để chấm bài. Danh sách lệnh `git` dùng để đối chiếu ở từng chương nằm trong
[Phụ lục B](phu-luc-b-doi-chieu-git.md).

### Rồi mới tới pytest

Khi một hành vi đã ổn định và đáng được bảo vệ khỏi hồi quy, chuyển nó thành
test chính thức trong `tests/`. Không bao giờ coi việc viết test là **điều
kiện tiên quyết** để sang chương sau — coi nó là việc chốt lại chương vừa
xong.

---

## 0.8. Quy ước code

Bốn quy ước, áp dụng suốt 16 chương.

**1. Tên lệnh và tên hàm bám sát Git thật.**

```python
hash_object(data, obj_type)      # không phải compute_sha(content, kind)
write_tree(repo, path)           # không phải snapshot_directory(...)
```

Lý do: khi bí, bạn mở đúng trang `man git-hash-object` hoặc Pro Git tương
ứng là ra. Ánh xạ 1–1 giữa thứ bạn viết và thứ Git có là công cụ học tập
mạnh nhất ở đây.

**2. Mọi đường dẫn nội bộ đi qua `repo.gitdir_path(...)`.**

```python
path = repo.gitdir_path("objects", sha[:2], sha[2:])     # ĐÚNG
path = repo.worktree + "/.tinigit/objects/" + sha[:2]    # SAI
```

Chỉ có **một** chỗ trong toàn dự án biết cấu trúc thư mục `.tinigit/` trông
như thế nào (xem [Chương 2](02-repository.md)). Ngày bạn muốn đổi tên
`.tinigit` thành `.mygit`, chỉ cần sửa một dòng.

**3. Chưa làm thì `raise NotImplementedError`, đừng `pass`.**

```python
def write_tree(repo, path):
    raise NotImplementedError("Chương 4")
```

`pass` trả về `None` một cách im lặng và sẽ nổ ở chỗ khác, cách đó 200 dòng.
`NotImplementedError` nổ ngay tại chỗ, kèm địa chỉ.

**4. Mỗi hàm public có docstring nêu rõ kiểu vào/ra và đơn vị.**

```python
def read_object(repo: Repository, sha: str) -> tuple[ObjectType, bytes]:
    """
    Args:
        repo: kho cần đọc.
        sha: 40 ký tự hex.
    Returns:
        (obj_type, data) — data là nội dung THÔ, đã bỏ header.
    """
```

Trong dự án này, phần lớn lỗi là **lỗi nhầm dạng dữ liệu**: hex 40 ký tự hay
20 byte thô? Đã nén hay chưa nén? Có header hay chưa? Ghi rõ ra là cách rẻ
nhất để giảm con số đó. Chương 4 sẽ cho bạn thấy vì sao.

---

## 0.9. Bức tranh 15 chương tới

```
                    ┌─────────────────┐
                    │      blob       │  Ch.3   nội dung file
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │      tree       │  Ch.4   một thư mục
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │     commit      │  Ch.5   ảnh chụp + lịch sử
                    └────────┬────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
        ┌─────▼─────┐  ┌─────▼─────┐  ┌─────▼─────┐
        │   HEAD    │  │  branch   │  │ checkout  │  Ch.6–8
        └─────┬─────┘  └─────┬─────┘  └─────┬─────┘
              └──────────────┼──────────────┘
                             │
              ┌──────────────▼──────────────┐
              │   log · diff · merge        │  Ch.9–11
              └──────────────┬──────────────┘
                             │
              ┌──────────────▼──────────────┐
              │ remote · gc · pack · tốc độ │  Ch.12–15
              └─────────────────────────────┘
```

Bốn tầng dưới cùng chỉ là cách **đọc** và **trỏ lại** vào ba tầng trên. Đó
là lý do Chương 3, 4, 5 đáng để bạn làm thật kỹ.

---

## Checklist trước khi sang Chương 1

- [ ] `python -V` báo 3.8 trở lên
- [ ] `git --version` chạy được (cần cho việc đối chiếu)
- [ ] `.venv` đã kích hoạt
- [ ] `pip install -e .` chạy xong không lỗi
- [ ] `tinigit -h` in ra usage
- [ ] `pytest -v tests/` báo xanh
- [ ] Bạn hiểu vì sao có cả `demo/` lẫn `tests/`, và chúng khác nhau ở đâu

---

## Bài tập

**0.1 — Lệnh tắt.** Viết `Makefile` với `make test` (chạy pytest), `make
install` (`pip install -e .`), `make clean` (xoá `demo/` rác và
`__pycache__`). Kỷ luật rẻ nhất là kỷ luật tự động.

**0.2 — CI.** Thêm `.github/workflows/ci.yml` chạy `pytest` trên mỗi push.

**0.3 — Nhìn trước vào hang thỏ.** Chạy:

```bash
mkdir /tmp/soi && cd /tmp/soi && git init -q
echo "hello" > a.txt && git add a.txt && git commit -qm "first"
find .git -type f | sort
```

Chưa cần hiểu gì cả. Chỉ cần trả lời: có bao nhiêu file trong `.git/objects/`?
Vì sao lại là con số đó, khi bạn mới commit **một** file? Chương 1 sẽ giải
thích, nhưng hãy tự đoán trước.

---

## Tóm tắt

- **src-layout** ép bạn cài package thật trước khi test — test đo đúng thứ
  người khác sẽ nhận.
- **`[project.scripts]`** là toàn bộ phép màu đằng sau lệnh `tinigit`.
- **Không phụ thuộc ngoài**: `hashlib` + `zlib` + `os` là đủ để làm lại Git.
- Hai lớp kiểm chứng: **`demo/` để nhìn**, **`git` thật để chấm điểm**.
  pytest đến sau, để chốt.
- Quy ước sống còn: mọi đường dẫn `.tinigit/` đi qua `repo.gitdir_path()`.

---

[Mục lục](MUC-LUC.md) | [Chương 1: Mô hình object →](01-mo-hinh-object.md)
