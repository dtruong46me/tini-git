# Chương 6 — HEAD & refs: "tôi đang ở đâu"

> **Mục tiêu**: gom toàn bộ việc đọc/ghi con trỏ vào một module, xử lý được
> cả detached HEAD, và có `tinigit status`.
>
> **Thời lượng**: ~2 giờ
> **Bạn sẽ viết**: `src/tinigit/refs.py`, lệnh `tinigit status`
> **Yêu cầu trước**: [Chương 5](05-commit.md)

---

## 6.1. Câu hỏi mở đầu

Chương 5 kết thúc với một món nợ: `cli.py` đang tự tay cắt chuỗi
`"ref: refs/heads/"` và tự mở file ref. Chương này trả nợ đó, đồng thời trả
lời:

- Vì sao HEAD phải trỏ tới **tên nhánh** chứ không trỏ thẳng tới commit? Trỏ
  thẳng thì sao?
- "Detached HEAD" là gì, và vì sao Git lại cảnh báo dữ dội đến thế?
- Vì sao `refs/heads/master` có thể **không tồn tại** mà repo vẫn hợp lệ?

---

## 6.2. Hai tầng gián tiếp

```
   .tinigit/HEAD                .tinigit/refs/heads/master        objects/
   ┌───────────────────┐        ┌─────────────────────┐      ┌──────────────┐
   │ ref: refs/heads/  │───────▶│ a1b2c3d4e5f6...     │─────▶│ commit object│
   │ master            │        │                     │      └──────────────┘
   └───────────────────┘        └─────────────────────┘
        symbolic ref                     ref                   nội dung bất biến
```

Ba tầng, hai lần gián tiếp. Vì sao không cho HEAD trỏ thẳng vào commit?

Vì hai thứ này **đổi vào những lúc khác nhau**:

| Hành động | Đổi HEAD? | Đổi ref nhánh? |
|---|---|---|
| `commit` | Không | **Có** — nhánh tiến lên |
| `checkout <nhánh khác>` | **Có** | Không |
| `branch <tên mới>` | Không | Tạo file mới |

Nhờ tầng gián tiếp, `commit` chỉ cần biết "tôi đang trên nhánh nào" rồi ghi
đè đúng một file — không phải đụng tới HEAD. Còn `checkout` chỉ đổi HEAD —
không đụng tới nhánh nào cả. Hai lệnh, hai file, không giẫm chân nhau.

### Detached HEAD

`HEAD` có đúng hai dạng:

```
ref: refs/heads/master\n        # gắn với nhánh (attached)
a1b2c3d4e5f6...\n               # trỏ thẳng commit (detached)
```

Detached không phải trạng thái lỗi. Nó là trạng thái **"đang xem một commit,
không đứng trên nhánh nào"** — hoàn toàn hợp lệ để đọc code, chạy test,
`checkout` sang chỗ khác.

Nó nguy hiểm ở đúng một điểm: nếu bạn **commit** khi đang detached, HEAD sẽ
tiến lên commit mới, nhưng **không nhánh nào trỏ tới nó**. Rời đi chỗ khác là
mất tên gọi, và không còn đường quay lại trừ khi bạn chép tay SHA ra (hoặc
dùng reflog — thứ `tinigit` không có).

```
   Trước khi commit khi detached:        Sau khi checkout đi nơi khác:

   master ──▶ C1                          master ──▶ C1
                                                      
   HEAD ──▶ C2 (mới)                      C2  ← không ai trỏ tới. Mồ côi.
```

Với `tinigit`, commit mồ côi sẽ tồn tại tới khi bạn chạy
[`gc`](13-gc.md) — đúng như Git thật.

### Unborn branch, một lần nữa

Ngay sau `init`: `HEAD` = `ref: refs/heads/master` nhưng file
`refs/heads/master` **không tồn tại**. Đây là đáp án câu hỏi thứ ba ở mục
6.1 — và cũng là lý do `refs.py` phải phân biệt rõ ba trạng thái, chứ không
phải hai:

| Trạng thái | HEAD chứa | File ref |
|---|---|---|
| Bình thường | `ref: refs/heads/x` | Tồn tại |
| **Unborn** | `ref: refs/heads/x` | **Không tồn tại** |
| Detached | 40 ký tự hex | (không liên quan) |

Gộp "unborn" vào "lỗi" là sai — repo mới `init` chưa commit lần nào chính là
trạng thái đó, và `status` phải nói được điều đó.

---

## 6.3. Thiết kế `refs.py`

`src/tinigit/refs.py`:

```python
"""HEAD and refs: the mutable pointers into the object store."""

import os
from typing import Optional

from tinigit.repository import Repository


def read_head(repo: Repository) -> tuple[str, str]:
    """
    Đọc .tinigit/HEAD.

    Returns:
        ("ref", "refs/heads/master")  nếu HEAD gắn với một nhánh
        ("sha", "a1b2c3...")          nếu detached
    """
    raise NotImplementedError("Bài tập 6.1")


def write_head(repo: Repository, target: str, symbolic: bool = True) -> None:
    """
    Ghi HEAD.
        symbolic=True  -> ghi "ref: refs/heads/<target>\\n"
        symbolic=False -> ghi "<sha>\\n"  (detached)
    """
    raise NotImplementedError("Bài tập 6.1")


def current_branch(repo: Repository) -> Optional[str]:
    """Tên nhánh hiện tại, hoặc None nếu detached."""
    raise NotImplementedError("Bài tập 6.2")


def read_ref(repo: Repository, ref: str) -> Optional[str]:
    """
    Đọc SHA từ một ref (vd "refs/heads/master").
    Trả về None nếu file ref chưa tồn tại (unborn branch).
    """
    raise NotImplementedError("Bài tập 6.2")


def write_ref(repo: Repository, ref: str, sha: str) -> None:
    """Ghi SHA vào một ref, tạo thư mục cha nếu cần."""
    raise NotImplementedError("Bài tập 6.2")


def resolve_head(repo: Repository) -> Optional[str]:
    """
    SHA commit mà HEAD đang trỏ tới, đi qua mọi tầng gián tiếp.
    Trả về None nếu đang ở unborn branch (chưa có commit nào).
    """
    raise NotImplementedError("Bài tập 6.3")
```

### `resolve_head` — pseudo-code

```
resolve_head(repo):
    (kind, value) = read_head(repo)
    nếu kind == "sha":   return value            # detached: đã là commit sha
    return read_ref(repo, value)                 # có thể None → unborn
```

Ba dòng, nhưng đây là hàm được gọi nhiều nhất trong sáu chương còn lại:
`commit` cần nó để lấy parent, `log` cần nó để biết bắt đầu từ đâu, `checkout`
và `merge` cần nó để biết "ours" là gì.

**Lưu ý — `None` ở đây là một giá trị hợp lệ, không phải lỗi.** Nó nghĩa là
"chưa có commit nào". Mọi hàm gọi tới đều phải xử lý: `commit` hiểu là
"không có parent", `log` hiểu là "in ra: chưa có lịch sử", `checkout` hiểu là
"không có gì để khôi phục". Đừng để `None` lọt xuống rồi nổ ở `read_object`
với thông báo `Object None not found`.

### Chuẩn hoá kiểu chuỗi ref

Chọn **một** quy ước và giữ suốt dự án. Khuyến nghị: mọi API nội bộ dùng
**đường dẫn ref đầy đủ**:

```
"refs/heads/master"       ← dạng chuẩn nội bộ, dùng ở mọi chữ ký hàm
"master"                  ← chỉ ở tầng CLI, và đổi sang dạng đầy đủ ngay
```

Vì sao? Vì [Chương 12](12-remote.md) sẽ thêm `refs/remotes/...`. Nếu API nội
bộ chỉ nhận tên nhánh trần, đến lúc đó bạn phải sửa mọi chữ ký hàm.

---

## 6.4. `tinigit status`

Ba trạng thái, ba thông điệp — bám sát Git thật cho dễ đối chiếu:

```bash
# vừa init, chưa commit
$ tinigit status
On branch master

No commits yet

# bình thường
$ tinigit status
On branch master
Latest commit: a1b2c3d first

# detached
$ tinigit status
HEAD detached at a1b2c3d
```

Ở phạm vi chương này, `status` **không** so sánh thư mục làm việc với commit
(chưa có `diff` — [Chương 10](10-diff.md)). Nó chỉ trả lời "tôi đang ở đâu",
đúng như tên gọi của chương.

---

## 6.5. Dọn nợ từ Chương 5

Đoạn code tạm trong `cli.py` giờ rút lại còn:

```python
    elif args.command == "commit":
        repo = Repository.find(".")
        tree_sha = tree.write_tree(repo, repo.worktree)

        parent_sha = refs.resolve_head(repo)              # None nếu unborn
        commit_sha = commit.write_commit(repo, tree_sha, parent_sha, author, args.message)

        kind, value = refs.read_head(repo)
        if kind == "ref":
            refs.write_ref(repo, value, commit_sha)       # nhánh tiến lên
        else:
            refs.write_head(repo, commit_sha, symbolic=False)   # detached: HEAD tiến lên
        ...
```

Hết chuỗi `"ref: refs/heads/"` rải rác trong `cli.py`. Và nhánh `else` vừa
thêm một tính năng "miễn phí": **commit khi đang detached** giờ hoạt động
đúng — HEAD tiến lên, không nhánh nào bị đụng tới. Đó chính là hành vi của
Git thật, và bạn có nó chỉ vì đã tách module cho đúng.

---

## 6.6. Kiểm chứng

### Kịch bản CLI

```bash
mkdir /tmp/head-lab && cd /tmp/head-lab && tinigit init

$ tinigit status
On branch master

No commits yet

$ printf 'a\n' > a.txt && tinigit commit -m "first"
[master a1b2c3d] first

$ cat .tinigit/HEAD
ref: refs/heads/master
$ cat .tinigit/refs/heads/master
a1b2c3d...

# detached bằng tay
$ echo "$(cat .tinigit/refs/heads/master)" > .tinigit/HEAD
$ tinigit status
HEAD detached at a1b2c3d
```

Đối chiếu với Git thật cho từng trạng thái:

```bash
cd /tmp/head-lab && git init -q && git add -A && git commit -qm first
git status                          # On branch main / nothing to commit
git checkout --detach -q HEAD
git status | head -1                # HEAD detached at <sha>
```

### pytest

`tests/test_ch06_refs.py`:

```python
from tinigit.repository import Repository
from tinigit import refs


def test_head_after_init_is_symbolic_and_unborn(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))

    assert refs.read_head(repo) == ("ref", "refs/heads/master")
    assert refs.current_branch(repo) == "master"
    assert refs.read_ref(repo, "refs/heads/master") is None    # unborn
    assert refs.resolve_head(repo) is None


def test_write_and_resolve_ref(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    refs.write_ref(repo, "refs/heads/master", "a" * 40)

    assert refs.read_ref(repo, "refs/heads/master") == "a" * 40
    assert refs.resolve_head(repo) == "a" * 40


def test_detached_head(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    refs.write_head(repo, "b" * 40, symbolic=False)

    assert refs.read_head(repo) == ("sha", "b" * 40)
    assert refs.current_branch(repo) is None
    assert refs.resolve_head(repo) == "b" * 40


def test_ref_file_ends_with_newline(tmp_path):
    """Khớp Git thật tới từng byte."""
    repo = Repository.init(str(tmp_path / "r"))
    refs.write_ref(repo, "refs/heads/x", "c" * 40)

    with open(repo.gitdir_path("refs", "heads", "x")) as f:
        assert f.read() == "c" * 40 + "\n"
```

---

## 6.7. Đối chiếu Git thật

| Điểm | Git thật | tinigit |
|---|---|---|
| Dạng HEAD | `ref: ...` hoặc SHA — giống hệt | Giống |
| Packed refs | `.git/packed-refs` gộp nhiều ref vào một file | Không — mỗi ref một file |
| Reflog | `.git/logs/HEAD` ghi lại mọi lần HEAD đổi → cứu được commit mồ côi | Không (bài tập 6.6) |
| `symbolic-ref` | Lệnh riêng để đọc/ghi HEAD | Nằm trong `refs.py` |
| Ref lồng nhau | `refs/heads/feature/login` (có `/` trong tên) | Hoạt động tự nhiên vì ref là đường dẫn file |
| Khoá file khi ghi | Ghi `.lock` rồi `rename` (nguyên tử) | Ghi thẳng (bài tập 6.5) |

---

## Bài tập

**6.1 — `read_head` / `write_head`.** Cài đặt. Chú ý `.strip()` khi đọc và
`\n` khi ghi.

**6.2 — `current_branch`, `read_ref`, `write_ref`.** `read_ref` trả `None`
cho ref chưa tồn tại; `write_ref` tự tạo thư mục cha (cần cho ref lồng nhau
như `refs/heads/feature/login`).

**6.3 — `resolve_head`** và dọn nợ Chương 5: sửa `cli.py` dùng `refs.*`.

**6.4 — `tinigit status`** với đủ ba trạng thái ở mục 6.4.

**6.5 — Ghi ref an toàn.** Sửa `write_ref` ghi ra file `<ref>.lock` rồi
`os.replace` sang tên thật. Vì sao `os.replace` an toàn hơn ghi trực tiếp?
(Gợi ý: chuyện gì xảy ra nếu tiến trình bị giết giữa lúc ghi?)

**6.6 (Nâng cao — reflog).** Mỗi lần `write_ref`/`write_head` được gọi, ghi
thêm một dòng vào `.tinigit/logs/HEAD`:

```
<sha cũ> <sha mới> <author> <timestamp>\t<mô tả thao tác>
```

Rồi viết `tinigit reflog` in ngược danh sách đó. Đây chính là mạng lưới an
toàn giúp cứu commit mồ côi ở mục 6.2 — và nó chỉ tốn khoảng 20 dòng.

---

## Tóm tắt

- Hai tầng gián tiếp: `HEAD` → ref nhánh → commit. Có tầng đó vì `commit` và
  `checkout` đổi hai file khác nhau, không giẫm chân nhau.
- `HEAD` có đúng hai dạng: `ref: refs/heads/x` (attached) hoặc SHA
  (detached).
- **Ba** trạng thái cần phân biệt: bình thường, **unborn** (ref chưa tồn
  tại), detached. `resolve_head` trả `None` cho unborn — đó là giá trị hợp
  lệ, không phải lỗi.
- Commit khi detached thì **HEAD** tiến lên, không nhánh nào đổi → commit mồ
  côi.
- Quy ước nội bộ: mọi API dùng đường dẫn ref **đầy đủ** (`refs/heads/x`),
  tên trần chỉ tồn tại ở tầng CLI.
- File ref kết thúc bằng `\n` — chi tiết nhỏ, nhưng là điều kiện khớp Git.

---

[← Chương 5: Commit](05-commit.md) | [Mục lục](MUC-LUC.md) | [Chương 7: Branch →](07-branch.md)
