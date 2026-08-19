# Chương 10 — Diff: so hai ảnh chụp

> **Mục tiêu**: so hai tree để biết file nào thêm/xoá/sửa, rồi so từng dòng
> bên trong file đã sửa.
>
> **Thời lượng**: ~2.5 giờ
> **Bạn sẽ viết**: `src/tinigit/diff.py`, lệnh `tinigit diff`
> **Yêu cầu trước**: [Chương 9](09-log.md)

---

## 10.1. Câu hỏi mở đầu

Git **không lưu** diff — nó lưu ảnh chụp
([Chương 1](01-mo-hinh-object.md#13-bốn-nguyên-thuỷ)). Vậy `git diff` tính ra
diff từ đâu, và vì sao vẫn nhanh?

- Làm sao biết một thư mục con hàng nghìn file **không đổi** mà không cần
  duyệt vào trong?
- Git phát hiện "file bị đổi tên" bằng cách nào, trong khi tree chẳng lưu gì
  về chuyện đó?
- Diff của file nhị phân thì sao?

---

## 10.2. Hai tầng diff

```
   TẦNG 1 — diff cây:  tree A  vs  tree B   →  file nào thêm / xoá / sửa
                                                        │
                                                        ▼
   TẦNG 2 — diff nội dung:  blob cũ vs blob mới  →  dòng nào thêm / bớt
```

Tầng 1 chỉ so SHA. Tầng 2 mới thật sự so nội dung, và **chỉ chạy trên những
file mà tầng 1 báo là "sửa"**. Tách bạch hai tầng là toàn bộ bí quyết hiệu
năng.

### Tầng 1: sức mạnh của Merkle tree

Đây là đáp án câu hỏi đầu tiên ở mục 10.1, và là lúc thiết kế ở
[Chương 4](04-tree.md#42-tree-là-gì) đền đáp:

```
so_tree(repo, sha_a, sha_b, prefix=""):
    nếu sha_a == sha_b:  return []          # ← DỪNG. Cả cây con giống hệt nhau.

    a = {name: (mode, sha) cho mỗi mục của read_tree(repo, sha_a)}
    b = {name: (mode, sha) cho mỗi mục của read_tree(repo, sha_b)}

    cho mỗi name trong sorted(a.keys() | b.keys()):
        nếu name chỉ có ở b:   → THÊM   prefix+name
        nếu name chỉ có ở a:   → XOÁ    prefix+name
        ngược lại, cả hai bên có:
            nếu sha giống nhau:  bỏ qua                 # không đổi
            nếu cả hai là tree:  đệ quy(prefix+name+"/")
            ngược lại:           → SỬA  prefix+name
```

Dòng đầu tiên là dòng quan trọng nhất của cả chương. Hai tree giống nhau ⟺
cùng SHA, nên **một phép so chuỗi 40 ký tự cắt bỏ cả một cây con** — có thể
là hàng chục nghìn file. Đây là lý do `git status` trên repo Linux kernel vẫn
xong trong tích tắc.

**Trường hợp biên đáng chú ý:** một bên là file, bên kia là thư mục cùng tên
(`docs` từ file thành thư mục). Coi là "xoá file + thêm cây" — đừng cố đệ quy
vào một blob.

### Tầng 2: `difflib` làm hộ

Python có sẵn thuật toán so dòng trong thư viện chuẩn:

```python
import difflib

lines = difflib.unified_diff(
    old_text.splitlines(keepends=True),
    new_text.splitlines(keepends=True),
    fromfile=f"a/{path}",
    tofile=f"b/{path}",
    lineterm="",
)
```

**Không cần tự viết thuật toán Myers.** Đó không phải phần dạy về Git, và
`difflib` đã dùng đúng họ thuật toán đó (LCS). Nếu muốn tự viết, hãy coi đó
là bài tập nâng cao 10.7 — sau khi diff đã chạy đúng.

### File nhị phân

Đáp án câu hỏi thứ ba: `difflib` làm việc trên **văn bản**. Cho nó bytes của
một file PNG thì hoặc nổ ở `decode()`, hoặc phun ra hàng nghìn dòng rác. Git
thật kiểm tra một đoạn đầu file, thấy byte 0 thì kết luận nhị phân và in:

```
Binary files a/logo.png and b/logo.png differ
```

Làm y hệt:

```python
def _is_binary(data: bytes) -> bool:
    return b"\0" in data[:8000]
```

Heuristic thô nhưng đủ dùng, và chính là thứ Git dùng.

---

## 10.3. Định dạng output

Bám sát unified diff của Git để so bằng mắt (và bằng `diff`):

```
diff --git a/a.txt b/a.txt
--- a/a.txt
+++ b/a.txt
@@ -1,3 +1,3 @@
 dòng không đổi
-dòng cũ
+dòng mới
 dòng không đổi
```

File mới thêm và file bị xoá có dạng riêng:

```
diff --git a/moi.txt b/moi.txt
new file mode 100644
--- /dev/null
+++ b/moi.txt
@@ -0,0 +1,2 @@
+dòng 1
+dòng 2
```

---

## 10.4. Ba cách gọi

```bash
tinigit diff <sha1> <sha2>       # so hai commit (hoặc hai tree)
tinigit diff <sha>               # so commit đó với thư mục làm việc
tinigit diff                     # so HEAD với thư mục làm việc
```

Dạng thứ hai và ba cần một tree "ảo" cho thư mục làm việc. Mẹo: gọi
`tree.write_tree(repo, repo.worktree)` — nó ghi thêm vài object vào kho (hơi
phí, và tạo rác cho [Chương 13](13-gc.md)), nhưng cho phép **dùng lại y
nguyên** hàm `so_tree`. Với dự án học tập, đổi một chút lãng phí lấy sự đơn
giản là lựa chọn đúng. (Bài tập 10.5 là cách làm không ghi gì.)

Đối số cũng nên nhận cả commit lẫn tree SHA: nếu đối tượng là `commit`, lấy
`read_commit(...)["tree"]`; nếu đã là `tree` thì dùng thẳng.

---

## 10.5. Kiểm chứng

```bash
mkdir /tmp/diff-lab && cd /tmp/diff-lab && tinigit init && git init -q

printf 'mot\nhai\nba\n' > a.txt
printf 'giu nguyen\n'   > b.txt
tinigit commit -m "first" && git add -A && git commit -qm first
C1=$(cat .tinigit/refs/heads/master)

printf 'mot\nHAI\nba\n' > a.txt      # sửa
printf 'noi dung moi\n' > c.txt      # thêm
rm b.txt                             # xoá
tinigit commit -m "second" && git add -A && git commit -qm second
C2=$(cat .tinigit/refs/heads/master)

$ tinigit diff $C1 $C2
```

So trực tiếp với Git thật:

```bash
diff <(git diff HEAD~1 HEAD) <(tinigit diff $C1 $C2)
```

Sẽ có khác biệt nhỏ (Git in thêm dòng `index abc123..def456 100644`), nhưng
phần `@@` và các dòng `+`/`-` phải trùng khớp.

`tests/test_ch10_diff.py`:

```python
from tinigit.repository import Repository
from tinigit import objects, tree, diff


def _tree_with(repo, files: dict) -> str:
    """Dựng tree thẳng từ dict {tên: bytes}, không cần đụng đĩa."""
    entries = b""
    for name in sorted(files):
        sha = objects.write_object(repo, files[name], "blob")
        entries += f"100644 {name}\0".encode() + bytes.fromhex(sha)
    return objects.write_object(repo, entries, "tree")


def test_identical_trees_have_no_changes(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    t = _tree_with(repo, {"a.txt": b"x\n"})
    assert diff.diff_trees(repo, t, t) == []


def test_detects_add_remove_modify(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    t1 = _tree_with(repo, {"a.txt": b"cu\n", "b.txt": b"giu\n"})
    t2 = _tree_with(repo, {"a.txt": b"moi\n", "c.txt": b"them\n"})

    changes = {path: kind for kind, path, *_ in diff.diff_trees(repo, t1, t2)}
    assert changes == {"a.txt": "modified", "b.txt": "deleted", "c.txt": "added"}


def test_unchanged_files_are_not_reported(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    t1 = _tree_with(repo, {"a.txt": b"x\n", "giu.txt": b"y\n"})
    t2 = _tree_with(repo, {"a.txt": b"z\n", "giu.txt": b"y\n"})

    paths = [path for _, path, *_ in diff.diff_trees(repo, t1, t2)]
    assert paths == ["a.txt"]


def test_binary_files_are_not_line_diffed(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    t1 = _tree_with(repo, {"i.png": b"\x89PNG\x00\x01"})
    t2 = _tree_with(repo, {"i.png": b"\x89PNG\x00\x02"})

    out = diff.format_diff(repo, t1, t2)
    assert "Binary files" in out
```

---

## 10.6. Đối chiếu Git thật

| Điểm | Git thật | tinigit |
|---|---|---|
| Cắt nhánh khi SHA trùng | Có | Có — dòng quan trọng nhất |
| Thuật toán so dòng | Myers (mặc định), có `--histogram`, `--patience` | `difflib` |
| Phát hiện đổi tên | Có — so **độ tương tự nội dung** giữa file bị xoá và file được thêm (`-M`) | Không (bài tập 10.4) |
| Nhận diện nhị phân | Kiểm tra byte 0 ở đầu file | Giống |
| Dòng `index ...` | Có | Không |
| `--stat`, `--color` | Có | Bài tập 10.3 |

Về đổi tên — đáp án câu hỏi thứ hai ở mục 10.1: tree **không lưu** thông tin
đổi tên, và commit cũng không. Git **suy đoán** nó lúc hiển thị: nếu một file
bị xoá và một file được thêm có nội dung giống nhau trên 50%, nó gọi đó là
rename. Nói cách khác, `R  cu.txt -> moi.txt` trong output của `git status`
không phải dữ liệu được lưu — nó là kết quả của một heuristic chạy lúc bạn
gõ lệnh.

---

## Bài tập

**10.1 — `diff_trees(repo, sha_a, sha_b)`** trả về
`[(kind, path, old_sha, new_sha), ...]` với `kind` ∈ {added, deleted,
modified}. Nhớ dòng cắt nhánh khi SHA trùng.

**10.2 — `format_diff`** in unified diff bằng `difflib`, có xử lý file nhị
phân và các dạng `new file` / `deleted file`.

**10.3 — `--stat`.** In tóm tắt kiểu Git:

```
 a.txt | 2 +-
 c.txt | 1 +
 2 files changed, 2 insertions(+), 1 deletion(-)
```

**10.4 — Phát hiện đổi tên.** Với mỗi cặp (file xoá, file thêm), tính độ
tương tự bằng `difflib.SequenceMatcher(...).ratio()`; trên 0.5 thì báo là
rename. Chạy trên trường hợp bạn tự đổi tên một file và xem nó bắt đúng
không.

**10.5 — Diff thư mục làm việc mà không ghi object.** Viết một hàm dựng danh
sách `(path, sha)` cho worktree bằng `hash_object` (không `write_object`), rồi
so với tree. Vì sao cách này tốt hơn cho `status`?

**10.6 — Checkout thông minh (nối tiếp bài 8.1).** Dùng `diff_trees` để
`checkout` chỉ chạm vào file thật sự khác nhau giữa tree hiện tại và tree
đích, thay vì xoá sạch rồi ghi lại. Đo thời gian trên thư mục 1000 file để
thấy khác biệt.

**10.7 (Nâng cao)** — Tự cài thuật toán LCS bằng quy hoạch động, rồi in
unified diff từ kết quả. So output với `difflib` trên vài chục file để tự
kiểm tra.

---

## Tóm tắt

- Git **lưu ảnh chụp**, còn diff thì **tính lúc bạn hỏi**.
- Hai tầng: **so tree** (chỉ so SHA) rồi mới **so nội dung** (chỉ trên file
  đã sửa).
- Dòng quan trọng nhất: `if sha_a == sha_b: return` — cắt trọn một cây con
  bằng một phép so chuỗi. Toàn bộ tốc độ của `status`/`diff` nằm ở đó.
- File nhị phân: phát hiện bằng byte 0 trong 8000 byte đầu, và **không** so
  dòng.
- **Đổi tên không được lưu ở đâu cả** — nó là heuristic so độ tương tự, chạy
  lúc hiển thị.
- Dùng `difflib`; tự viết Myers không dạy thêm gì về Git.

---

[← Chương 9: Log](09-log.md) | [Mục lục](MUC-LUC.md) | [Chương 11: Merge →](11-merge.md)
