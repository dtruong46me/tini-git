# Chương 2 — Repository: repo nằm ở đâu

> **Mục tiêu**: viết lớp `Repository` — thứ trả lời hai câu hỏi "tạo kho mới
> ở đâu" và "kho đang dùng nằm ở đâu", và là **ranh giới duy nhất** giữa
> logic Git và hệ thống file.
>
> **Thời lượng**: ~2 giờ
> **Bạn sẽ viết**: `src/tinigit/repository.py`, lệnh `tinigit init`
> **Yêu cầu trước**: [Chương 1](01-mo-hinh-object.md)

---

## 2.1. Câu hỏi mở đầu

Bạn đang ở `~/du-an/src/lib/` và gõ:

```bash
git status
```

Git trả lời đúng, dù `.git` nằm tít trên `~/du-an/`. Hỏi kỹ hơn:

- Git tìm `.git` bằng cách nào? Có biến môi trường nào giấu ở đâu không?
- Nếu `~/du-an/` **và** `~/du-an/src/` đều có `.git`, cái nào thắng?
- Chạy `git status` ở `/tmp` (không phải repo) thì nó dừng tìm lúc nào?
- Vì sao `git init` hai lần không xoá mất lịch sử của bạn?

Bốn câu này định nghĩa toàn bộ hành vi của chương này. Code chỉ ~40 dòng,
nhưng mỗi dòng là một quyết định.

---

## 2.2. Vì sao cần một lớp riêng cho việc này

Mọi lệnh về sau — `hash-object`, `commit`, `branch`, `checkout` — đều bắt đầu
bằng cùng một việc: *xác định đang thao tác trên kho nào, và các file nội bộ
của nó nằm ở đâu*.

Nếu không gom việc đó vào một chỗ, mỗi lệnh sẽ tự nối chuỗi đường dẫn:

```python
# objects.py
path = repo_root + "/.tinigit/objects/" + sha[:2] + "/" + sha[2:]
# refs.py
path = repo_root + "/.tinigit/refs/heads/" + name
# commit.py
path = repo_root + "\\.tinigit\\HEAD"        # ai đó viết trên Windows
```

Ba chỗ, ba kiểu, và ngày bạn muốn đổi `.tinigit` thành `.mygit` thì phải đi
lùng khắp dự án. `Repository` là **chokepoint**: chỉ nó biết cấu trúc bên
trong `.tinigit/` trông ra sao.

```
                 ┌─────────────────────────┐
CLI (cli.py) ───▶│      Repository         │
                 │  worktree, gitdir       │
                 │  gitdir_path(*parts)    │
                 └───────────┬─────────────┘
                             │ các module khác chỉ biết "repo",
                             │ không biết cấu trúc .tinigit/
                 ┌───────────▼─────────────┐
                 │ objects · tree · commit │
                 │ chỉ gọi gitdir_path()   │
                 └─────────────────────────┘
```

Ranh giới trách nhiệm rất rõ: `repository.py` trả lời **"ở đâu"**, các module
sau trả lời **"nội dung ra sao"**. Nó tuyệt đối không biết blob/tree/commit
là gì.

---

## 2.3. Hai khái niệm: worktree và gitdir

```
~/du-an/                    ← worktree: nơi file thật của bạn nằm
├── README.md
├── src/
│   └── app.py
└── .tinigit/               ← gitdir: nơi tinigit cất dữ liệu của nó
    ├── HEAD
    ├── objects/
    └── refs/heads/
```

| Tên | Là gì | Ai quan tâm |
|---|---|---|
| **worktree** | Thư mục làm việc — file bạn sửa hằng ngày | Người dùng |
| **gitdir** | `worktree/.tinigit` — kho dữ liệu nội bộ | `tinigit` |

Git thật cho phép hai thứ này tách rời (`--git-dir`, `--work-tree`, worktree
phụ, bare repo). `tinigit` cố tình ràng buộc `gitdir = worktree/.tinigit` —
đơn giản hoá có chủ đích, và nếu sau này muốn tách, chỉ cần sửa **một dòng**
trong `__init__`.

---

## 2.4. Cấu trúc `.tinigit/` sau khi `init`

```
.tinigit/
├── HEAD                 # "ref: refs/heads/master\n"
├── objects/             # rỗng — Chương 3 sẽ đổ đầy
└── refs/
    └── heads/           # rỗng — Chương 7 sẽ đổ đầy
```

Ba thứ, và hai trong ba là thư mục rỗng.

**Lưu ý — vì sao tạo sẵn `objects/` và `refs/heads/` khi chưa module nào
dùng?** Vì cấu trúc thư mục là **hợp đồng** mà các chương sau dựa vào.
`objects.py` (Chương 3) sẽ giả định `objects/` tồn tại; `branch.py` (Chương 7)
sẽ giả định `refs/heads/` tồn tại. Tạo sẵn ở đây nghĩa là các module đó không
cần mỗi lần ghi lại phải kiểm tra "thư mục có chưa".

**Lưu ý — `HEAD` trỏ tới một nhánh CHƯA TỒN TẠI.** Ngay sau `init`, file
`.tinigit/HEAD` chứa `ref: refs/heads/master`, nhưng `refs/heads/master` thì
**không có**. Đây không phải bug — đây chính là trạng thái *unborn branch*
của Git thật: bạn đang đứng trên một nhánh chưa có commit nào. Đến commit đầu
tiên (Chương 5), file ref đó mới được tạo. Thử với Git thật mà xem:

```bash
mkdir /tmp/moi && cd /tmp/moi && git init -q
cat .git/HEAD              # ref: refs/heads/main
ls .git/refs/heads/        # rỗng
```

---

## 2.5. Cài đặt

`src/tinigit/repository.py`:

```python
"""Git repository management."""

import os


class Repository:
    GITDIR_NAME = ".tinigit"

    def __init__(self, worktree: str):
        self.worktree = os.path.abspath(worktree)
        self.gitdir = os.path.join(self.worktree, self.GITDIR_NAME)

    def gitdir_path(self, *parts: str) -> str:
        """
        Đường dẫn tới một file/thư mục bên trong .tinigit/
        vd: repo.gitdir_path("refs", "heads", "master")
            -> <worktree>/.tinigit/refs/heads/master
        """
        return os.path.join(self.gitdir, *parts)
```

Bốn quyết định trong mười dòng này:

| Quyết định | Vì sao |
|---|---|
| `GITDIR_NAME` là **class attribute** | Một định nghĩa duy nhất, dùng chung bởi `init()` và `find()` — không thể lệch nhau. |
| `abspath(worktree)` **ngay trong `__init__`** | Chuẩn hoá một lần, để phần còn lại của chương trình không bao giờ phải bận tâm thư mục hiện hành là gì. Một `Repository` luôn biết chính xác nó ở đâu. |
| `gitdir` **tính sẵn**, không phải property | Nó là phép biến đổi thuần từ `worktree` và không đổi theo thời gian. |
| `gitdir_path(*parts)` nhận **nhiều đối số rời** | Để `os.path.join` tự lo dấu phân cách khác nhau giữa POSIX và Windows. Nếu nhận một chuỗi `"refs/heads/master"` đã nối sẵn, ta lại tự tay hardcode dấu `/`. |

### `init(path)`

```python
    @classmethod
    def init(cls, path: str) -> "Repository":
        repo = cls(path)

        if os.path.exists(repo.gitdir):
            raise Exception(f"Repository already exists at {repo.gitdir}")

        os.makedirs(repo.gitdir_path("objects"))
        os.makedirs(repo.gitdir_path("refs", "heads"))

        with open(repo.gitdir_path("HEAD"), "w") as f:
            f.write("ref: refs/heads/master\n")

        return repo
```

**Vì sao `raise` thay vì âm thầm bỏ qua?** Vì đây trả lời câu hỏi thứ tư ở
mục 2.1. `git init` thật thì *idempotent* — chạy lại trên repo có sẵn chỉ in
"Reinitialized" và **không** đụng vào `objects/` hay `refs/`. `tinigit` chọn
cách nghiêm khắc hơn: báo lỗi. Với dự án học tập, một thông báo lỗi rõ ràng
tốt hơn một hành vi "thông minh" mà bạn phải nhớ nó thông minh đến đâu. Điều
tuyệt đối không được làm là **ghi đè** — đó là mất dữ liệu vì gõ nhầm lệnh.

**Vì sao `\n` ở cuối HEAD?** Vì Git thật ghi thế, và mọi công cụ đọc file này
đều mong có nó. Chi tiết vụn vặt kiểu này chính là thứ làm cho hai định dạng
"khớp từng byte" hay không.

### `find(path)` — đi ngược lên

```python
    @classmethod
    def find(cls, path: str) -> "Repository":
        current_path = os.path.abspath(path)

        while True:
            candidate = os.path.join(current_path, cls.GITDIR_NAME)
            if os.path.isdir(candidate):
                return cls(current_path)

            parent = os.path.dirname(current_path)
            if parent == current_path:
                # Đã tới gốc filesystem
                raise Exception(f"No repository found in {path} or its parent directories.")

            current_path = parent
```

```
   src/lib/utils.py         (bắt đầu tìm từ đây)
        │  không thấy .tinigit ở src/lib/  → đi lên
        ▼
   src/                     │ không thấy → đi lên
        ▼
   du-an/                   ← .tinigit/ ở đây → TÌM THẤY, dừng
        ▼ (nếu ở đây cũng không có)
   /                        ← dirname("/") == "/" → raise
```

Bốn chi tiết, mỗi cái trả lời một câu hỏi ở mục 2.1:

- **Đi ngược lên** thay vì chỉ xét đúng `path` — vì người dùng gõ lệnh từ bất
  kỳ thư mục con nào. Đúng hành vi Git thật.
- **Dừng ở lần khớp ĐẦU TIÊN** — nên repo lồng nhau thì cái *gần nhất* thắng.
  Đây là câu trả lời cho câu hỏi thứ hai, và cũng là cách Git thật xử lý.
- **`isdir` chứ không phải `exists`** — để một *file* tên `.tinigit` (rác,
  tạo nhầm) không bị nhận nhầm là repo. Vòng lặp sẽ bỏ qua và đi tiếp lên
  trên. Chi tiết nhỏ, nhưng là ranh giới giữa "báo lỗi khó hiểu" và "chạy
  đúng".
- **Điều kiện dừng `parent == current`** — cách phát hiện "đã tới gốc
  filesystem" **không phụ thuộc hệ điều hành**. Đúng với cả `/` của POSIX lẫn
  `C:\` của Windows, vì `os.path.dirname` của gốc trả về chính nó. Đừng thay
  bằng `if current == "/"` hay đếm số vòng lặp.
- **Raise thay vì trả `None`** — mọi lệnh trừ `init` đều bắt buộc phải có
  repo hợp lệ. Báo lỗi ngay tại đây tốt hơn để `None` lọt xuống ba tầng code
  rồi mới nổ với thông báo vô nghĩa.

---

## 2.6. Nối dây vào CLI

`src/tinigit/cli.py` — thay `print("TODO")` của Chương 0:

```python
import argparse
import os
import sys

from tinigit.repository import Repository


def main():
    parser = argparse.ArgumentParser(description="tini-git: A tiny git implementation")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Initialize a new, empty repository.")
    init_parser.add_argument("path", nargs="?", default=".", help="Where to create the repository.")

    args = parser.parse_args()

    if args.command == "init":
        try:
            repo = Repository.init(os.path.abspath(args.path))
            print(f"Initialized empty tini-git repository in {repo.gitdir}")
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
```

**Khuôn mẫu xử lý lỗi** — mọi lệnh từ giờ đều theo đúng khuôn này:

```
try:
    <việc thật>
except Exception as e:
    in ra STDERR
    sys.exit(1)
```

Lỗi ra **stderr**, không phải stdout. Mã thoát **1**, không phải 0. Nghe hiển
nhiên, nhưng đó là điều kiện để `tinigit` dùng được trong shell script:

```bash
sha=$(tinigit hash-object a.txt) || exit 1    # chỉ hoạt động nếu exit code đúng
```

---

## 2.7. Kiểm chứng

### Lớp 1 — script nháp

`demo/scratch_repository.py`:

```python
import sys, os
sys.path.insert(0, "src")

from tinigit.repository import Repository

repo = Repository.init("/tmp/thu-repo")
print("worktree:", repo.worktree)
print("gitdir  :", repo.gitdir)
print("HEAD    :", repo.gitdir_path("HEAD"))

nested = os.path.join(repo.worktree, "a", "b", "c")
os.makedirs(nested, exist_ok=True)
print("find từ", nested, "->", Repository.find(nested).worktree)
```

```bash
rm -rf /tmp/thu-repo && python demo/scratch_repository.py
```

### Lớp 2 — kịch bản CLI

```bash
mkdir /tmp/thu && cd /tmp/thu

$ tinigit init
Initialized empty tini-git repository in /tmp/thu/.tinigit

$ find .tinigit | sort
.tinigit
.tinigit/HEAD
.tinigit/objects
.tinigit/refs
.tinigit/refs/heads

$ cat .tinigit/HEAD
ref: refs/heads/master

$ tinigit init                              # lần hai
Error: Repository already exists at /tmp/thu/.tinigit
$ echo $?
1
```

Đối chiếu với Git thật để thấy ta đang mô phỏng đúng cái gì:

```bash
$ mkdir /tmp/thu2 && cd /tmp/thu2 && git init -q
$ cat .git/HEAD          # ref: refs/heads/main — cùng dạng
$ ls .git/refs/heads/    # rỗng — cùng trạng thái unborn branch
```

### Lớp 3 — pytest

`tests/test_ch02_repository.py`:

```python
import os
import pytest
from tinigit.repository import Repository


def test_init_creates_layout(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))

    assert os.path.isdir(repo.gitdir)
    assert os.path.isdir(repo.gitdir_path("objects"))
    assert os.path.isdir(repo.gitdir_path("refs", "heads"))
    with open(repo.gitdir_path("HEAD")) as f:
        assert f.read() == "ref: refs/heads/master\n"


def test_init_twice_raises(tmp_path):
    Repository.init(str(tmp_path / "r"))
    with pytest.raises(Exception, match="already exists"):
        Repository.init(str(tmp_path / "r"))


def test_find_from_nested_dir(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    nested = tmp_path / "r" / "src" / "lib"
    nested.mkdir(parents=True)

    assert Repository.find(str(nested)).worktree == repo.worktree
```

`tmp_path` là fixture có sẵn của pytest: một thư mục tạm mới toanh cho mỗi
test, tự dọn sau khi chạy. Không bao giờ test filesystem trên thư mục thật.

Hai test còn thiếu — đó là bài tập 2.1 và 2.2.

---

## 2.8. Đối chiếu Git thật

| Điểm | Git thật | tinigit |
|---|---|---|
| Tên gitdir | `.git` | `.tinigit` — để chạy được **bên trong** một repo git mà không đụng nhau. Rất tiện khi đối chiếu. |
| worktree / gitdir | Tách rời được (`--git-dir`, bare repo, worktree phụ) | Luôn là `worktree/.tinigit` |
| `init` lại | "Reinitialized", không phá gì | Báo lỗi, exit 1 |
| Nhánh mặc định | `main` (bản mới) / `master` (bản cũ), cấu hình được | `master`, cố định |
| Nội dung sau init | Thêm `config`, `description`, `hooks/`, `info/` | Chỉ `HEAD`, `objects/`, `refs/heads/` |
| Tìm repo | Đi ngược lên, có `GIT_DIR`, `GIT_CEILING_DIRECTORIES`, kiểm tra ranh giới hệ thống file | Đi ngược lên, không có ngoại lệ nào |

Điểm đầu tiên đáng nhấn: vì gitdir tên khác nhau, bạn có thể `git init` **và**
`tinigit init` trong cùng một thư mục, rồi commit song song bằng cả hai để so
kết quả. Cả khoá học sẽ khai thác mẹo này.

---

## Bài tập

**2.1 — Test: không có repo nào.** Viết test khẳng định `Repository.find()`
trên một `tmp_path` trống (và mọi thư mục cha của nó cũng không có
`.tinigit`) sẽ `raise`. Gợi ý: `tmp_path` của pytest nằm dưới `/tmp`, nên hãy
chắc chắn bạn không vô tình đứng trong một repo `tinigit` thật.

**2.2 — Test: `.tinigit` là một FILE.** Tạo `tmp_path/r/.tinigit` như một
*file* rỗng, rồi gọi `find()` từ `tmp_path/r/`. Nó phải **bỏ qua** và đi tiếp
lên trên (rồi raise), chứ không được coi đó là repo. Nếu bạn đổi `isdir`
thành `exists` thì test này phải đỏ — hãy thử để tự thuyết phục mình.

**2.3 — `tinigit status` phiên bản 0.** Thêm lệnh `status` in ra:

```
Repository: /tmp/thu
On branch master
```

Đọc `HEAD`, cắt tiền tố `ref: refs/heads/` để lấy tên nhánh. Chưa cần xử lý
detached HEAD — [Chương 6](06-head-va-refs.md) sẽ làm đàng hoàng.

**2.4 (Hiểu `find`)** — Không chạy code, trả lời rồi mới kiểm chứng: có
`.tinigit/` ở cả `/a/` và `/a/b/`. Gọi `find("/a/b/c/d")` trả về worktree
nào? Còn `find("/a/x")`?

**2.5 (Nâng cao)** — Thêm hỗ trợ biến môi trường `TINIGIT_DIR`: nếu được đặt,
`find()` dùng thẳng nó và bỏ qua việc đi ngược lên. Đây chính là `GIT_DIR`
của Git thật. Cẩn thận: `gitdir` lúc này không còn nằm trong `worktree` nữa —
`__init__` phải sửa thế nào để không phá vỡ `gitdir_path()`?

---

## Tóm tắt

- `Repository` là **ranh giới duy nhất** giữa logic Git và hệ thống file. Mọi
  đường dẫn nội bộ đi qua `gitdir_path()`, không nơi nào khác nối chuỗi
  `.tinigit/...`.
- **worktree** = file của bạn; **gitdir** = `worktree/.tinigit` = dữ liệu của
  tinigit.
- `init()` tạo `objects/`, `refs/heads/`, `HEAD`, và **raise** nếu đã tồn tại
  — không bao giờ ghi đè.
- Sau `init`, `HEAD` trỏ tới một nhánh **chưa tồn tại** (unborn branch) —
  giống hệt Git thật, không phải bug.
- `find()` **đi ngược lên** tới gốc filesystem, dừng ở lần khớp đầu tiên, và
  kiểm tra `isdir` chứ không phải `exists`.
- Điều kiện dừng đúng là `parent == current`, không phải so với `"/"`.
- Khuôn mẫu CLI: lỗi ra **stderr**, `sys.exit(1)`.

---

[← Chương 1: Mô hình object](01-mo-hinh-object.md) | [Mục lục](MUC-LUC.md) | [Chương 3: Blob & kho object →](03-blob-va-kho-object.md)
