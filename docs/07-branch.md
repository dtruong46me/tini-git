# Chương 7 — Branch: nhánh chỉ là một file

> **Mục tiêu**: tạo, liệt kê, xoá nhánh — và hiểu vì sao thao tác vốn đắt đỏ
> ở các hệ quản lý phiên bản khác lại gần như miễn phí ở Git.
>
> **Thời lượng**: ~1.5 giờ
> **Bạn sẽ viết**: `src/tinigit/branch.py`, lệnh `tinigit branch`
> **Yêu cầu trước**: [Chương 6](06-head-va-refs.md)

---

## 7.1. Câu hỏi mở đầu

Ở Subversion, tạo nhánh nghĩa là **sao chép cả cây thư mục** trên server.
Ở Git, `git branch x` xong tức thì, kể cả với repo hàng GB. Vì sao?

- Tạo nhánh thực chất ghi bao nhiêu byte xuống đĩa?
- Xoá nhánh có xoá commit không? Chúng đi đâu?
- Vì sao Git từ chối xoá nhánh chưa merge, và cái "chưa merge" đó nó tính thế
  nào?

---

## 7.2. Toàn bộ sự thật về nhánh

```
.tinigit/refs/heads/
├── master        →  nội dung: "a1b2c3d4e5f6...\n"   (41 byte)
└── feature       →  nội dung: "a1b2c3d4e5f6...\n"   (41 byte)
```

Một nhánh là **một file 41 byte** chứa SHA của commit đỉnh. Hết.

| Thao tác | Thực chất là |
|---|---|
| Tạo nhánh | Tạo một file, ghi 41 byte |
| Chuyển nhánh | Sửa file `HEAD` ([Chương 8](08-checkout.md)) |
| Nhánh tiến lên | Ghi đè 41 byte đó ([Chương 5](05-commit.md)) |
| Xoá nhánh | `os.remove` một file |

Đó là đáp án câu hỏi đầu tiên. Không có gì được sao chép vì **không cần** sao
chép: lịch sử nằm trong các commit bất biến, dùng chung giữa mọi nhánh. Nhánh
chỉ là một cái tên dán vào một điểm trên đồ thị.

```
        C1 ──▶ C2 ──▶ C3        ◀── master
                 │
                 └──▶ C4 ──▶ C5  ◀── feature

    C1, C2 được DÙNG CHUNG. Không có bản sao nào.
```

Và đó cũng là đáp án câu hỏi thứ hai: xoá `feature` chỉ xoá cái nhãn. C4 và
C5 vẫn nằm nguyên trong `objects/`, chỉ là không còn ai trỏ tới — thành **mồ
côi**, và biến mất khi chạy [`gc`](13-gc.md). Đó là lý do bạn gần như luôn
cứu lại được nhánh vừa lỡ tay xoá, nếu còn nhớ SHA.

---

## 7.3. Ba hành vi của `tinigit branch`

```bash
$ tinigit branch                    # liệt kê, * đánh dấu nhánh hiện tại
* master
  feature

$ tinigit branch feature            # tạo tại commit hiện tại (KHÔNG chuyển sang)
$ tinigit branch -d feature         # xoá
Deleted branch feature (was a1b2c3d).
```

**Lưu ý — `branch <tên>` tạo nhánh nhưng KHÔNG chuyển sang nó.** Đây là hành
vi của Git thật và hay làm người mới bối rối. Muốn tạo-và-chuyển là
`checkout -b`, thuộc [Chương 8](08-checkout.md).

### Thiết kế `branch.py`

```python
"""Branches: named files under refs/heads/ pointing at commits."""

import os
from typing import Optional

from tinigit import refs
from tinigit.repository import Repository


def list_branches(repo: Repository) -> list[tuple[str, str, bool]]:
    """
    Returns:
        [(tên, sha, is_current), ...] — sắp theo tên.
    """
    raise NotImplementedError("Bài tập 7.1")


def create_branch(repo: Repository, name: str, sha: Optional[str] = None) -> None:
    """
    Tạo nhánh `name` trỏ tới `sha` (mặc định: commit hiện tại của HEAD).

    Raises:
        Exception: nếu nhánh đã tồn tại, hoặc chưa có commit nào.
    """
    raise NotImplementedError("Bài tập 7.2")


def delete_branch(repo: Repository, name: str) -> str:
    """Xoá nhánh, trả về SHA nó từng trỏ tới (để in ra cho người dùng)."""
    raise NotImplementedError("Bài tập 7.3")
```

### Bốn kiểm tra bắt buộc

Phần khó của chương này không phải logic mà là **các trường hợp cần từ chối**:

| Tình huống | Phải làm gì | Vì sao |
|---|---|---|
| Nhánh đã tồn tại | Raise | Nếu không, `branch master` sẽ âm thầm reset nhánh master về commit hiện tại — mất công việc, không một lời cảnh báo. |
| Chưa có commit nào (unborn) | Raise, thông báo rõ ràng | Không có SHA nào để ghi vào file ref. Git thật cũng từ chối. |
| Xoá nhánh **đang đứng trên** | Raise | HEAD sẽ trỏ tới một ref không tồn tại. Repo không hỏng hẳn, nhưng mọi lệnh sau đó đều lạ. |
| Xoá nhánh không tồn tại | Raise | Báo lỗi rõ hơn là im lặng thành công. |

Ba dòng đầu đều là biến thể của cùng một nguyên tắc: **im lặng ghi đè là tội
nặng nhất mà một công cụ quản lý phiên bản có thể phạm phải.**

### `list_branches` — pseudo-code

```
list_branches(repo):
    dir = repo.gitdir_path("refs", "heads")
    current = refs.current_branch(repo)          # None nếu detached

    result = []
    cho mỗi name trong sorted(os.listdir(dir)):
        sha = refs.read_ref(repo, "refs/heads/" + name)
        result.append((name, sha, name == current))
    return result
```

**Lưu ý — nhánh có `/` trong tên.** `feature/login` được lưu thành
`refs/heads/feature/login`, tức là **thư mục `feature/` chứa file `login`**.
`os.listdir` phẳng sẽ trả về `"feature"` (một thư mục) và bạn in ra một nhánh
không tồn tại. Muốn đúng thì phải `os.walk` và ghép lại đường dẫn tương đối.
Đây là bài tập 7.5 — và cũng là lý do khuyến nghị ở
[Chương 6](06-head-va-refs.md#63-thiết-kế-refspy) là dùng đường dẫn ref đầy đủ
ở mọi API nội bộ.

---

## 7.4. Kiểm chứng

```bash
mkdir /tmp/branch-lab && cd /tmp/branch-lab && tinigit init
printf 'a\n' > a.txt && tinigit commit -m "first"

$ tinigit branch
* master

$ tinigit branch feature
$ tinigit branch
  feature
* master

$ diff .tinigit/refs/heads/master .tinigit/refs/heads/feature
                                    # không khác gì — cùng trỏ một commit

$ tinigit branch feature
Error: branch 'feature' already exists

$ tinigit branch -d master
Error: cannot delete the branch you are currently on

$ tinigit branch -d feature
Deleted branch feature (was a1b2c3d).
```

Đối chiếu với Git thật:

```bash
cd /tmp/branch-lab && git init -q && git add -A && git commit -qm first
git branch feature
ls -R .git/refs/heads/              # cùng cấu trúc: một file mỗi nhánh
cat .git/refs/heads/feature         # cùng nội dung: một SHA + \n
```

`tests/test_ch07_branch.py`:

```python
import pytest
from tinigit.repository import Repository
from tinigit import refs, branch


def _repo_with_commit(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    refs.write_ref(repo, "refs/heads/master", "a" * 40)
    return repo


def test_create_and_list(tmp_path):
    repo = _repo_with_commit(tmp_path)
    branch.create_branch(repo, "feature")

    names = [(n, cur) for n, _, cur in branch.list_branches(repo)]
    assert names == [("feature", False), ("master", True)]


def test_new_branch_points_at_same_commit(tmp_path):
    repo = _repo_with_commit(tmp_path)
    branch.create_branch(repo, "feature")

    assert refs.read_ref(repo, "refs/heads/feature") == "a" * 40


def test_duplicate_branch_raises(tmp_path):
    repo = _repo_with_commit(tmp_path)
    branch.create_branch(repo, "feature")
    with pytest.raises(Exception, match="already exists"):
        branch.create_branch(repo, "feature")


def test_cannot_delete_current_branch(tmp_path):
    repo = _repo_with_commit(tmp_path)
    with pytest.raises(Exception, match="currently on"):
        branch.delete_branch(repo, "master")


def test_create_before_first_commit_raises(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))     # unborn
    with pytest.raises(Exception):
        branch.create_branch(repo, "feature")
```

---

## 7.5. Đối chiếu Git thật

| Điểm | Git thật | tinigit |
|---|---|---|
| Lưu trữ | `refs/heads/<tên>` + `packed-refs` | Chỉ file rời |
| `-d` vs `-D` | `-d` từ chối nếu nhánh chưa được merge; `-D` ép xoá | Chỉ có `-d`, xoá thẳng (bài tập 7.4) |
| Upstream tracking | `branch.<tên>.merge` trong config | Không |
| Tên hợp lệ | `git check-ref-format` — cấm khoảng trắng, `..`, `~`, `^`, `:`... | Không kiểm tra (bài tập 7.6) |
| `branch -m` (đổi tên) | Có | Không |

Về `-d` vs `-D`, đáp án câu hỏi thứ ba ở mục 7.1: "chưa merge" nghĩa là commit
đỉnh của nhánh đó **không nằm trong tập tổ tiên** của HEAD. Git tính điều này
bằng đúng thuật toán đi ngược đồ thị mà bạn sẽ viết ở
[Chương 9](09-log.md), và dùng lại ở [Chương 11](11-merge.md). Nên hãy quay
lại làm bài tập 7.4 sau khi học xong Chương 9 — lúc đó nó chỉ còn là ba dòng.

---

## Bài tập

**7.1 — `list_branches`** và `tinigit branch` (không đối số), có dấu `*`.

**7.2 — `create_branch`** với đủ hai kiểm tra: đã tồn tại, và unborn.

**7.3 — `delete_branch`** với đủ hai kiểm tra: đang đứng trên, và không tồn
tại. In ra `Deleted branch <tên> (was <7 ký tự đầu sha>).` như Git thật.

**7.4 — `-d` an toàn (làm sau Chương 9).** Từ chối xoá nếu commit đỉnh của
nhánh không nằm trong tập tổ tiên của HEAD; thêm `-D` để ép.

**7.5 — Nhánh có `/` trong tên.** Cho `list_branches` dùng `os.walk` để
`feature/login` hiển thị đúng. Viết test cho nó.

**7.6 — Kiểm tra tên hợp lệ.** Từ chối tên chứa khoảng trắng, `..`, `~`, `^`,
`:`, hoặc bắt đầu bằng `-`. Vì sao `-` ở đầu lại nguy hiểm? (Gợi ý: nghĩ tới
`tinigit branch -d`.)

**7.7 (Hiểu mô hình)** — Không chạy code, trả lời rồi kiểm chứng: bạn đang
trên `master` tại C3, tạo `feature`, rồi commit hai lần trên `master`. Lúc
này `refs/heads/feature` chứa gì? Có object nào bị nhân bản không? `feature`
"tụt lại" bao nhiêu commit, và bạn tính con số đó bằng cách nào?

---

## Tóm tắt

- Một nhánh = **một file 41 byte** trong `refs/heads/`. Tạo nhánh không sao
  chép gì cả.
- Các commit **dùng chung** giữa mọi nhánh; nhánh chỉ là cái nhãn trỏ vào một
  điểm trên đồ thị.
- Xoá nhánh **không** xoá commit — chúng thành mồ côi tới khi `gc` chạy.
- `branch <tên>` **không** chuyển sang nhánh đó. Đó là việc của `checkout -b`.
- Phần khó nhất là các trường hợp từ chối: đã tồn tại, unborn, đang đứng
  trên, không tồn tại. **Im lặng ghi đè là tội nặng nhất.**
- Nhánh có `/` trong tên là thư mục lồng nhau trong `refs/heads/` —
  `os.listdir` phẳng sẽ ra kết quả sai.

---

[← Chương 6: HEAD & refs](06-head-va-refs.md) | [Mục lục](MUC-LUC.md) | [Chương 8: Checkout →](08-checkout.md)
