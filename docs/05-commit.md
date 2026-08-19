# Chương 5 — Commit: gắn ảnh chụp vào lịch sử

> **Mục tiêu**: viết commit object đầu tiên, cập nhật ref của nhánh, và có
> một `tinigit commit -m` chạy được end-to-end. Đây là chương khép lại phần
> "kho object".
>
> **Thời lượng**: ~2.5 giờ
> **Bạn sẽ viết**: `src/tinigit/commit.py`, lệnh `tinigit commit -m`
> **Yêu cầu trước**: [Chương 4](04-tree.md)

---

## 5.1. Câu hỏi mở đầu

Tree đã mô tả được "dự án trông thế nào". Còn thiếu: *khi nào*, *ai*, *vì
sao*, và *trước đó là gì*. Commit bổ sung đúng bốn thứ đó.

Câu hỏi dẫn đường:

- Vì sao commit có **cả `author` lẫn `committer`**? Khi nào chúng khác nhau?
- Commit hai lần với **cùng nội dung, cùng message** có ra cùng SHA không?
- Commit **đầu tiên** khác các commit sau ở chỗ nào trên đĩa?
- Vì sao `git commit` gần như tức thời, kể cả trên repo khổng lồ?

---

## 5.2. Định dạng commit

Khác với tree, commit object là **văn bản UTF-8 thuần** — đọc bằng mắt được:

```
tree 452af30b17e3031f77b6c3f06b0d123c7c28be54
parent dfa3c441a2aad81b3f04ce0411aa63603ce9eb91
author Alice <alice@example.com> 1700000000 +0700
committer Alice <alice@example.com> 1700000000 +0700

first commit
```

Quy tắc:

| Dòng | Bắt buộc? | Ghi chú |
|---|---|---|
| `tree <40 hex>` | Có, luôn là dòng đầu | Ảnh chụp toàn bộ dự án |
| `parent <40 hex>` | Không có ở commit đầu tiên | **Lặp lại nhiều dòng** khi merge (Chương 11) |
| `author ...` | Có | Người **viết** thay đổi |
| `committer ...` | Có | Người **đưa** thay đổi vào lịch sử |
| (dòng trống) | Có, đúng một dòng | Ngăn header với message |
| message | Có | Nhiều dòng cũng được; kết thúc bằng `\n` |

Đây cũng là điểm khác biệt lớn với tree: SHA trong commit ở dạng **hex 40 ký
tự**, không phải 20 byte thô. Tree là **ngoại lệ duy nhất** trong toàn bộ
Git — nhớ kỹ để khỏi lẫn.

### Định dạng chữ ký người

```
Alice <alice@example.com> 1700000000 +0700
▲                         ▲          ▲
tên                       │          └── lệch múi giờ, đúng 5 ký tự
                          └── Unix timestamp (giây kể từ 1970-01-01 UTC)
```

Timestamp là **UTC tuyệt đối**; phần `+0700` chỉ ghi lại "lúc đó người này
đang ở múi giờ nào" để hiển thị cho đẹp. Hai người ở hai múi giờ commit cùng
một khoảnh khắc sẽ có cùng số timestamp, khác phần lệch giờ.

```python
import time

def _timestamp() -> str:
    t = int(time.time())
    offset = -time.timezone if not time.daylight else -time.altzone
    sign = "+" if offset >= 0 else "-"
    hh, mm = divmod(abs(offset) // 60, 60)
    return f"{t} {sign}{hh:02d}{mm:02d}"
```

### `author` và `committer` khác nhau lúc nào

Đáp án câu hỏi thứ nhất ở mục 5.1. Trong 99% trường hợp chúng giống hệt nhau.
Chúng tách ra khi commit được **chuyển tay**:

- `git rebase` / `cherry-pick`: bạn *áp dụng lại* thay đổi của người khác —
  `author` vẫn là họ, `committer` là bạn, thời gian committer là bây giờ.
- Vá gửi qua email (`git am`): tác giả là người gửi vá, committer là
  maintainer.

Đây là lý do rebase làm SHA đổi dù nội dung y hệt: dòng `committer` đổi →
bytes đổi → SHA đổi. `tinigit` luôn đặt hai dòng bằng nhau, nhưng vẫn ghi cả
hai để đúng định dạng.

### Commit là hàm thuần của nội dung nó

Đáp án câu hỏi thứ hai: **không**, hai lần commit thường ra hai SHA khác nhau
— vì timestamp đã đổi. Nhưng nếu bạn cố định mọi trường, SHA sẽ trùng tuyệt
đối. Tự kiểm chứng:

```bash
$ python3 -c "
import hashlib
body = b'''tree 452af30b17e3031f77b6c3f06b0d123c7c28be54
author Alice <alice@example.com> 1700000000 +0700
committer Alice <alice@example.com> 1700000000 +0700

first commit
'''
print(hashlib.sha1(b'commit %d\0' % len(body) + body).hexdigest())
"
dfa3c441a2aad81b3f04ce0411aa63603ce9eb91

$ GIT_AUTHOR_NAME=Alice GIT_AUTHOR_EMAIL=alice@example.com \
  GIT_COMMITTER_NAME=Alice GIT_COMMITTER_EMAIL=alice@example.com \
  GIT_AUTHOR_DATE="1700000000 +0700" GIT_COMMITTER_DATE="1700000000 +0700" \
  git commit-tree 452af30b17e3031f77b6c3f06b0d123c7c28be54 -m "first commit"
dfa3c441a2aad81b3f04ce0411aa63603ce9eb91
```

Hai dòng, cùng một chuỗi. Chín dòng Python bên trên **là** một nửa của
`git commit`. Đây cũng là cách bạn sẽ viết test đối chiếu ở mục 5.6 — cố định
timestamp, rồi so với `git commit-tree`.

Nhớ chi tiết cuối: message kết thúc bằng `\n`. Nhìn hexdump ở cuối commit
thật: `... first commit.` với byte cuối là `0a`.

---

## 5.3. `commit -m` làm những gì

Đây là lệnh đầu tiên chạm vào **cả bốn** nguyên thuỷ.

```
tinigit commit -m "thông điệp"
        │
        ├─ 1. write_tree(repo, worktree)          → tree_sha    (Chương 4)
        │
        ├─ 2. đọc .tinigit/HEAD                    → "ref: refs/heads/master"
        │
        ├─ 3. đọc .tinigit/refs/heads/master
        │        ├─ file tồn tại  → parent_sha = nội dung file
        │        └─ KHÔNG tồn tại → parent_sha = None (commit đầu tiên)
        │
        ├─ 4. write_commit(...)                    → commit_sha
        │
        └─ 5. GHI ĐÈ .tinigit/refs/heads/master = commit_sha + "\n"
```

Bước 5 là bước làm nên lịch sử. Bốn bước đầu chỉ **thêm** object bất biến vào
kho; bước 5 **dời con trỏ**. Trước bước 5, commit vừa viết tồn tại nhưng
không ai với tới được. Sau bước 5, nó là đỉnh của nhánh.

Và đây là đáp án câu hỏi thứ tư ở mục 5.1: `git commit` nhanh vì phần lớn
công việc là **không làm gì cả** — các blob không đổi thì `write_object` thấy
SHA đã tồn tại và bỏ qua ngay; chỉ những tree nằm trên đường từ gốc xuống file
vừa sửa là được ghi mới. Còn việc "cập nhật nhánh" chỉ là ghi 41 byte.

Bước 3 cũng chính là đáp án câu hỏi thứ ba: commit đầu tiên khác ở chỗ file
`refs/heads/master` **chưa tồn tại** (trạng thái unborn branch từ
[Chương 2](02-repository.md#24-cấu-trúc-tinigit-sau-khi-init)). Không có
parent, và commit này sẽ là commit gốc của cả cây.

---

## 5.4. Thiết kế `commit.py`

`src/tinigit/commit.py`:

```python
"""Commit objects: tie a tree snapshot to author, message, and history."""

from typing import Optional

from tinigit import objects
from tinigit.repository import Repository


def write_commit(
    repo: Repository,
    tree_sha: str,
    parent_sha: Optional[str],
    author: str,
    message: str,
) -> str:
    """
    Ghi một commit object.

    Args:
        tree_sha:   SHA hex của tree gốc (từ tree.write_tree).
        parent_sha: SHA hex của commit cha, hoặc None nếu là commit đầu tiên.
        author:     "Tên <email>" — phần timestamp do hàm này tự thêm.
        message:    thông điệp commit.
    Returns:
        SHA hex 40 ký tự của commit.
    """
    raise NotImplementedError("Bài tập 5.1")


def read_commit(repo: Repository, sha: str) -> dict:
    """
    Đọc và phân tích một commit object.

    Returns:
        {"tree": str, "parents": list[str], "author": str,
         "committer": str, "message": str}
    """
    raise NotImplementedError("Bài tập 5.2")
```

### `write_commit` — pseudo-code

```
write_commit(repo, tree_sha, parent_sha, author, message):
    when = timestamp()                      # "1700000000 +0700"

    lines = ["tree " + tree_sha]
    nếu parent_sha:  lines.append("parent " + parent_sha)
    lines.append(f"author {author} {when}")
    lines.append(f"committer {author} {when}")
    lines.append("")                        # DÒNG TRỐNG ngăn header/message
    lines.append(message)

    body = "\n".join(lines)
    nếu không body.endswith("\n"):  body += "\n"

    return objects.write_object(repo, body.encode(), "commit")
```

**Lưu ý — `parents` là danh sách, ngay từ bây giờ.** Chữ ký hàm chỉ nhận một
`parent_sha`, nhưng `read_commit` phải trả về **`parents: list[str]`**. Merge
commit ở [Chương 11](11-merge.md) có hai dòng `parent`, và
[Chương 9 (log)](09-log.md) sẽ đi trên đồ thị đó. Nếu bây giờ bạn thiết kế
`read_commit` trả về `parent: str`, Chương 9 sẽ phải sửa lại từ đầu. Đây là
một trong số rất ít chỗ đáng "nhìn xa" trước một chương.

### `read_commit` — pseudo-code

```
read_commit(repo, sha):
    (obj_type, data) = objects.read_object(repo, sha)
    nếu obj_type != "commit":  raise

    text = data.decode()
    header_part, message = text.split("\n\n", 1)     # cắt tại dòng trống ĐẦU TIÊN

    result = {"parents": [], "message": message}
    cho mỗi dòng trong header_part.split("\n"):
        key, value = dòng.split(" ", 1)
        nếu key == "parent":  result["parents"].append(value)
        ngược lại:            result[key] = value
    return result
```

Hai điểm:

- **`split("\n\n", 1)` — có số `1`.** Message hoàn toàn có thể chứa dòng
  trống (đoạn mô tả dài, thân commit theo quy ước). Chỉ được cắt tại dòng
  trống **đầu tiên**. Cùng loại bẫy với `split(b"\0", 1)` ở
  [Chương 3](03-blob-va-kho-object.md#34-cài-đặt).
- **`parent` xử lý riêng** vì nó lặp lại được; các key khác chỉ xuất hiện một
  lần.

---

## 5.5. Nối dây CLI

```
tinigit commit -m "thông điệp"
```

```python
    elif args.command == "commit":
        try:
            repo = Repository.find(".")

            tree_sha = tree.write_tree(repo, repo.worktree)

            branch = _current_branch(repo)                    # "master"
            ref_path = repo.gitdir_path("refs", "heads", branch)
            parent_sha = None
            if os.path.exists(ref_path):
                with open(ref_path) as f:
                    parent_sha = f.read().strip()

            author = "Your Name <you@example.com>"            # xem lưu ý dưới
            commit_sha = commit.write_commit(
                repo, tree_sha, parent_sha, author, args.message)

            os.makedirs(os.path.dirname(ref_path), exist_ok=True)
            with open(ref_path, "w") as f:
                f.write(commit_sha + "\n")

            print(f"[{branch} {commit_sha[:7]}] {args.message}")
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
```

**Lưu ý — đoạn đọc HEAD/ref ở trên là tạm.** Nó đang tự tay cắt chuỗi
`"ref: refs/heads/"` và tự mở file ref, tức là đang **phá vỡ nguyên tắc "chỉ
một chỗ biết cấu trúc"** của [Chương 0 mục 0.8](00-bat-dau.md#08-quy-ước-code).
Chấp nhận được ở chương này, vì `refs.py` chưa tồn tại.
[Chương 6](06-head-va-refs.md) sẽ gom toàn bộ phần đó vào một module riêng và
đoạn code này rút lại còn hai dòng. Hãy để lại một dòng `# TODO: Chương 6` để
nhớ.

**Lưu ý — `author` đang hardcode.** Git thật đọc `user.name`/`user.email` từ
config. `tinigit` chưa có config; đọc từ biến môi trường `TINIGIT_AUTHOR` với
giá trị mặc định là đủ, và cũng chính là thứ giúp bạn cố định author khi
viết test đối chiếu.

---

## 5.6. Kiểm chứng

### Lớp 1 — script nháp

`demo/scratch_commit.py`:

```python
import sys
sys.path.insert(0, "src")

from tinigit.repository import Repository
from tinigit import tree, commit

repo = Repository.find(".")
tree_sha = tree.write_tree(repo, repo.worktree)
sha = commit.write_commit(repo, tree_sha, None, "Alice <a@b.c>", "thu nghiem")

print("commit:", sha)
print(commit.read_commit(repo, sha))
```

### Lớp 2 — kịch bản CLI

```bash
mkdir /tmp/commit-lab && cd /tmp/commit-lab
tinigit init
printf 'hello\n' > a.txt

$ tinigit commit -m "first"
[master a1b2c3d] first

$ cat .tinigit/refs/heads/master           # ref vừa được TẠO
a1b2c3d...

$ tinigit cat-file -p $(cat .tinigit/refs/heads/master)
tree 68aba62e560c0ebc3396e8ae9335232cd93a3f60
author Alice <a@b.c> 1700000000 +0700
committer Alice <a@b.c> 1700000000 +0700

first
```

Commit thứ hai — lần này phải có dòng `parent`:

```bash
printf 'hello world\n' > a.txt
$ tinigit commit -m "second"
[master e4f5a6b] second

$ tinigit cat-file -p $(cat .tinigit/refs/heads/master) | head -2
tree 9f2c...
parent a1b2c3d...          # ← chính là commit đầu tiên
```

### Lớp 3 — đối chiếu với Git thật

Commit chứa timestamp, nên muốn so SHA thì phải **cố định mọi biến**. Dùng
`git commit-tree` (lệnh plumbing nhận thẳng tree SHA):

```bash
cd /tmp/commit-lab && git init -q && git add -A

TREE=$(tinigit write-tree)                     # tree của tinigit
GIT_AUTHOR_NAME=Alice GIT_AUTHOR_EMAIL=a@b.c \
GIT_COMMITTER_NAME=Alice GIT_COMMITTER_EMAIL=a@b.c \
GIT_AUTHOR_DATE="1700000000 +0700" GIT_COMMITTER_DATE="1700000000 +0700" \
git commit-tree $TREE -m "first"
```

So chuỗi đó với kết quả `write_commit` khi bạn truyền đúng cùng author,
message và timestamp `1700000000 +0700`. Trùng nghĩa là định dạng của bạn
chuẩn tới từng byte.

**Lưu ý — muốn test được, timestamp phải tiêm được từ ngoài.** Hãy cho
`write_commit` nhận thêm tham số tuỳ chọn `when: Optional[str] = None`; nếu
`None` thì tự tính bằng `time.time()`. Đây là mẹo chung khi test bất cứ thứ
gì phụ thuộc đồng hồ: đừng gọi `time.time()` sâu trong lõi, hãy cho phép
truyền giá trị vào.

### Lớp 4 — pytest

`tests/test_ch05_commit.py`:

```python
import subprocess
from tinigit.repository import Repository
from tinigit import objects, tree, commit

WHEN = "1700000000 +0700"
AUTHOR = "Alice <alice@example.com>"


def test_first_commit_has_no_parent(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    t = objects.write_object(repo, b"", "tree")
    sha = commit.write_commit(repo, t, None, AUTHOR, "first", when=WHEN)

    assert commit.read_commit(repo, sha)["parents"] == []


def test_second_commit_links_to_parent(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    t = objects.write_object(repo, b"", "tree")
    c1 = commit.write_commit(repo, t, None, AUTHOR, "first", when=WHEN)
    c2 = commit.write_commit(repo, t, c1, AUTHOR, "second", when=WHEN)

    assert commit.read_commit(repo, c2)["parents"] == [c1]


def test_multiline_message_survives(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    t = objects.write_object(repo, b"", "tree")
    msg = "tieu de\n\nthan commit, co dong trong o tren\n"
    sha = commit.write_commit(repo, t, None, AUTHOR, msg, when=WHEN)

    assert commit.read_commit(repo, sha)["message"] == msg


def test_matches_real_git_commit_tree(tmp_path):
    """Cố định mọi trường → SHA phải trùng `git commit-tree`."""
    root = tmp_path / "r"
    root.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    repo = Repository.init(str(root))

    tree_sha = tree.write_tree(repo, str(root))
    ours = commit.write_commit(repo, tree_sha, None, AUTHOR, "first", when=WHEN)

    env = {
        "GIT_AUTHOR_NAME": "Alice", "GIT_AUTHOR_EMAIL": "alice@example.com",
        "GIT_COMMITTER_NAME": "Alice", "GIT_COMMITTER_EMAIL": "alice@example.com",
        "GIT_AUTHOR_DATE": WHEN, "GIT_COMMITTER_DATE": WHEN,
        "PATH": "/usr/bin:/bin",
    }
    theirs = subprocess.run(
        ["git", "commit-tree", tree_sha, "-m", "first"],
        cwd=root, env=env, capture_output=True, text=True,
    ).stdout.strip()

    assert ours == theirs
```

---

## 5.7. Đối chiếu Git thật

| Điểm | Git thật | tinigit |
|---|---|---|
| Nguồn của tree | Index (`git add`) | Thẳng từ thư mục làm việc |
| Danh tính | `user.name` / `user.email` trong config | Hardcode / biến môi trường |
| GPG ký commit | Có (`gpgsig` header) | Không |
| Encoding header | Có (`encoding`) khi message không phải UTF-8 | Luôn UTF-8 |
| Cập nhật ref | Qua reflog, có khoá file | Ghi thẳng file ref |
| Commit rỗng | Từ chối trừ khi `--allow-empty` | Không kiểm tra |

---

## Bài tập

**5.1 — `write_commit`.** Cài đặt, có tham số `when` tuỳ chọn để test được.
Tiêu chí nghiệm thu: `test_matches_real_git_commit_tree` xanh.

**5.2 — `read_commit`.** Cài đặt, trả về `parents` là **list**.

**5.3 — `tinigit commit -m`.** Nối dây đầy đủ 5 bước ở mục 5.3.

**5.4 — Danh tính từ môi trường.** Đọc author từ `TINIGIT_AUTHOR`, mặc định
`"tinigit user <tinigit@localhost>"`. Báo lỗi rõ ràng nếu chuỗi không có dạng
`Tên <email>`.

**5.5 (Hiểu định dạng)** — Không chạy code, trả lời rồi mới kiểm chứng:

a) Commit hai lần liên tiếp mà **không sửa file nào** — hai commit có cùng
   `tree` không? Cùng SHA không? Vì sao?
b) Nếu `read_commit` dùng `split("\n\n")` mà quên số `1`, commit nào sẽ làm
   nó hỏng?
c) Nếu bỏ dòng `committer`, `tinigit` vẫn tự đọc lại được. Nhưng
   `git cat-file -p` trên object đó nói gì? Thử xem.

**5.6 — Commit rỗng.** Cho `commit` báo lỗi nếu `tree_sha` trùng với tree của
commit cha (không có gì thay đổi), trừ khi có cờ `--allow-empty`. Bạn sẽ cần
`read_commit` của commit cha — dùng lại được ngay.

**5.7 (Nâng cao — `--amend`)** — Thêm `tinigit commit --amend -m "msg mới"`:
viết một commit mới với **cùng parent** như commit hiện tại (chứ không phải
lấy commit hiện tại làm parent), rồi trỏ ref sang commit mới. Sau khi làm
xong, hãy tự trả lời: commit cũ đi đâu? Còn đọc lại được bằng
`tinigit cat-file -p <sha cũ>` không? (Có — và [Chương 13](13-gc.md) sẽ là
lúc nó thật sự biến mất.)

---

## Tóm tắt

- Commit = văn bản thuần: `tree`, `parent`* , `author`, `committer`, dòng
  trống, message.
- SHA trong commit là **hex 40 ký tự**. Tree là ngoại lệ duy nhất dùng 20
  byte thô.
- `author` = người viết, `committer` = người đưa vào lịch sử. Khác nhau khi
  rebase/cherry-pick/`git am` — và đó là lý do rebase làm đổi SHA.
- `read_commit` phải trả **`parents: list`** ngay từ bây giờ, vì merge
  (Chương 11) có hai cha.
- `commit -m` = `write_tree` → đọc HEAD → đọc ref (parent) → `write_commit` →
  **ghi đè ref**. Bước cuối mới là bước tạo ra lịch sử.
- Commit đầu tiên: file ref chưa tồn tại → không có `parent`.
- Muốn test được thứ phụ thuộc đồng hồ, phải **tiêm timestamp từ ngoài**.
- `git commit-tree` là công cụ đối chiếu chuẩn cho chương này.

---

[← Chương 4: Tree](04-tree.md) | [Mục lục](MUC-LUC.md) | [Chương 6: HEAD & refs →](06-head-va-refs.md)
