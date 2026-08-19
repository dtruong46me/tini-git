# Chương 4 — Tree: chụp ảnh một thư mục

> **Mục tiêu**: biến một thư mục trên đĩa thành **một** SHA duy nhất, và
> khôi phục lại được danh sách file từ SHA đó — khớp từng byte với
> `git write-tree`.
>
> **Thời lượng**: ~3 giờ
> **Bạn sẽ viết**: `src/tinigit/tree.py`, lệnh `write-tree` và `ls-tree`
> **Yêu cầu trước**: [Chương 3](03-blob-va-kho-object.md)

---

## 4.1. Câu hỏi mở đầu

Blob lưu nội dung file, nhưng **không lưu tên**. Vậy tên file nằm ở đâu? Và
làm sao gói cả một cây thư mục vào đúng một mã 40 ký tự?

Câu hỏi dẫn đường cho chương này:

- Vì sao tree lưu SHA ở dạng **20 byte nhị phân** thay vì 40 ký tự hex như
  mọi nơi khác?
- Vì sao thứ tự các mục trong tree lại quan trọng đến mức nếu sắp sai thì SHA
  sai theo?
- `git status` biết thư mục con không đổi bằng cách nào mà không cần duyệt
  vào trong?
- Vì sao Git **không** theo dõi được thư mục rỗng?

---

## 4.2. Tree là gì

Một tree object mô tả **đúng một thư mục** — không đệ quy trong bản thân nó,
mà bằng cách trỏ tới các tree khác:

```
tree 452af30b  (thư mục gốc)
 ├── 100644 hello.txt  ──▶ blob ce013625
 └── 40000  src        ──▶ tree 212c4fda
                              └── 100644 app.py ──▶ blob b80e3222
```

Vì mỗi SHA con đã tóm tắt toàn bộ nội dung bên dưới nó, **một SHA của tree
gốc là đủ để mô tả toàn bộ cây thư mục**. Đổi một byte trong `app.py`:

```
blob app.py đổi SHA  →  tree src đổi SHA  →  tree gốc đổi SHA
```

Domino chạy ngược từ lá lên gốc. Đây gọi là **Merkle tree**, và nó trả lời
câu hỏi thứ ba ở mục 4.1: nếu SHA của tree `src` không đổi, thì **chắc chắn**
không có gì bên trong `src/` đổi — khỏi cần duyệt. So một chuỗi 40 ký tự thay
vì `stat()` hàng nghìn file. Toàn bộ tốc độ của `git status` và `git diff`
nằm ở tính chất này.

---

## 4.3. Định dạng: nơi mọi người sai lần đầu

Data của một tree object (phần `data` được đưa vào `write_object` ở
[Chương 3](03-blob-va-kho-object.md)) là các mục nối đuôi nhau:

```
<mode> <name>\0<20 byte SHA thô><mode> <name>\0<20 byte SHA thô>...
        ▲     ▲                 ▲
        │     │                 └── KHÔNG có dấu phân cách giữa các mục
        │     └── byte 0
        └── một dấu cách
```

Hãy nhìn bytes thật của tree gốc ở [Chương 1](01-mo-hinh-object.md#14-lab-mổ-xẻ-một-git-thật):

```
00000000: 3130 3036 3434 2068 656c 6c6f 2e74 7874  100644 hello.txt
00000010: 00ce 0136 2503 0ba8 dba9 06f7 5696 7f9e  ...6%.......V...
00000020: 9ca3 9446 4a34 3030 3030 2073 7263 0021  ...FJ40000 src.!
00000030: 2c4f dae2 6c1d 9b9e cee8 0ce3 2817 6151  ,O..l.......(.aQ
00000040: 0646 63                                  .Fc
```

Bốn cái bẫy, cả bốn đều làm SHA sai mà không báo lỗi gì:

### Bẫy 1 — SHA là 20 byte thô, không phải 40 ký tự hex

Ở `refs/`, ở `HEAD`, ở output CLI, ở dòng `tree`/`parent` của commit: SHA là
**40 ký tự hex**. Đúng một chỗ dùng dạng nhị phân — chính là đây.

```python
bytes.fromhex(sha)      # "ce0136..." (40 ký tự) -> 20 byte, dùng khi GHI
raw.hex()               # 20 byte -> "ce0136..." (40 ký tự), dùng khi ĐỌC
```

Vì sao lại lệch chuẩn ở đúng chỗ này? Tiết kiệm một nửa dung lượng, ở nơi
lặp lại nhiều nhất trong toàn bộ kho. Một quyết định của năm 2005, và ta phải
sống chung với nó nếu muốn tương thích.

### Bẫy 2 — mode của thư mục là `40000`, không phải `040000`

`git cat-file -p` in ra `040000` cho đẹp cột. **Bytes thật thì là `40000`**,
năm ký tự. Nhìn lại hexdump: `34 30 30 30 30` = `"40000"`. Thêm số 0 ở đầu là
SHA sai ngay.

Ba mode duy nhất trong phạm vi khoá học:

| Mode | Nghĩa |
|---|---|
| `100644` | File thường |
| `100755` | File thường, có quyền thực thi |
| `40000` | Thư mục con (tree) |

(Git thật còn có `120000` cho symlink và `160000` cho submodule — ngoài phạm
vi.)

### Bẫy 3 — thứ tự các mục là bắt buộc, và quy tắc sắp xếp hơi lạ

Tree phải được sắp theo tên. Nhưng thư mục được so sánh **như thể tên nó có
thêm dấu `/` ở cuối**. Ví dụ thật:

```bash
$ ls
src.py    src/    srcZ

$ git cat-file -p $(git write-tree)
100644 blob 6178079...    src.py
040000 tree 271f0ca...    src
100644 blob f2ad6c7...    srcZ
```

`src` nằm **giữa** `src.py` và `srcZ`. Vì khoá sắp xếp thật sự là:

```
"src.py"   →  '.' = 0x2E
"src/"     →  '/' = 0x2F      ← dấu / được thêm vào cho thư mục
"srcZ"     →  'Z' = 0x5A
```

Sắp `sorted(names)` thuần tuý sẽ cho `src`, `src.py`, `srcZ` — sai thứ tự,
sai SHA, và **không có thông báo lỗi nào**. Bạn chỉ phát hiện khi so với
`git write-tree` và thấy hai chuỗi khác nhau.

Vì sao Git bắt buộc thứ tự? Vì cùng một thư mục phải luôn ra cùng một SHA,
bất kể `os.listdir` trả về theo thứ tự nào trên máy nào. Không có thứ tự
chuẩn thì dedupe sụp đổ.

### Bẫy 4 — không có mục nào cho thư mục rỗng

Git chỉ ghi nhận file. Một thư mục rỗng không sinh ra mục nào, nên không tồn
tại trong tree — đó là đáp án câu hỏi thứ tư ở mục 4.1, và là lý do người ta
phải bỏ file `.gitkeep` vào. Cứ thử `mkdir rong && git add -A && git write-tree`
mà xem: tree không đổi.

Hệ quả cho `write_tree`: một thư mục con **rỗng** (hoặc chỉ chứa toàn thư mục
rỗng) nên bị **bỏ qua**, không tạo tree con.

---

## 4.4. Thiết kế `tree.py`

`src/tinigit/tree.py`:

```python
"""Tree objects: snapshot a directory as an ordered list of entries."""

import os

from tinigit import objects
from tinigit.repository import Repository

# Mục của tree, ở dạng "dễ đọc" trong bộ nhớ: (mode, name, sha-hex-40)
TreeEntry = tuple[str, str, str]


def write_tree(repo: Repository, path: str) -> str:
    """
    Chụp ảnh thư mục `path` thành một tree object (đệ quy), trả về SHA.

    Args:
        repo: kho để ghi object vào.
        path: đường dẫn thư mục cần chụp.
    Returns:
        SHA-1 hex 40 ký tự của tree vừa ghi.
    """
    raise NotImplementedError("Bài tập 4.1")


def read_tree(repo: Repository, sha: str) -> list[TreeEntry]:
    """
    Đọc một tree object, trả về danh sách mục theo đúng thứ tự đã lưu.

    Returns:
        [(mode, name, sha_hex), ...] — sha ở dạng HEX 40 ký tự,
        đã đổi từ 20 byte thô trên đĩa.
    """
    raise NotImplementedError("Bài tập 4.2")
```

### Thuật toán `write_tree` — pseudo-code

```
write_tree(repo, path):
    entries = []

    cho mỗi name trong os.listdir(path):
        nếu name là ".tinigit" hoặc ".git":  bỏ qua
        full = path/name

        nếu full là thư mục:
            sub_sha = write_tree(repo, full)         # ĐỆ QUY trước
            nếu sub_sha là None:  bỏ qua             # thư mục rỗng
            entries.append(("40000", name, sub_sha))

        ngược lại (là file):
            data = đọc full ở dạng nhị phân
            blob_sha = objects.write_object(repo, data, "blob")
            mode = "100755" nếu file có quyền thực thi, ngược lại "100644"
            entries.append((mode, name, blob_sha))

    nếu entries rỗng:  return None                   # không tạo tree rỗng

    sắp xếp entries theo KHOÁ: name + ("/" nếu là thư mục)

    data = b""
    cho mỗi (mode, name, sha) trong entries:
        data += f"{mode} {name}\0".encode() + bytes.fromhex(sha)

    return objects.write_object(repo, data, "tree")
```

Bốn điểm đáng chú ý:

**1. Đệ quy TRƯỚC, rồi mới ghép mục.** Bạn không thể ghi mục cho thư mục con
nếu chưa biết SHA của nó, mà SHA đó chỉ có sau khi đã ghi xong toàn bộ bên
trong. Bottom-up là bắt buộc, không phải lựa chọn.

**2. Bỏ qua `.tinigit` (và `.git`).** Nếu không, `write-tree` sẽ chụp cả kho
object vào trong chính kho object — mỗi lần chạy lại phình lên. Đây là lỗi
kinh điển của bài này. Cứ thử một lần cho nhớ.

**3. Quyền thực thi:** `os.access(full, os.X_OK)` hoặc kiểm tra bit `0o111`
của `os.stat(full).st_mode`. Trên Windows khái niệm này không có — cứ trả
`100644` là chấp nhận được với phạm vi khoá học.

**4. Trả `None` cho thư mục rỗng**, và tầng gọi phải xử lý. Hoặc bạn đổi chữ
ký thành `Optional[str]` cho rõ ràng — tuỳ, miễn nhất quán.

### Thuật toán `read_tree` — pseudo-code

```
read_tree(repo, sha):
    (obj_type, data) = objects.read_object(repo, sha)
    nếu obj_type != "tree":  raise

    entries = []
    i = 0
    trong khi i < len(data):
        space = data.index(b" ", i)          # tìm dấu cách
        null  = data.index(b"\0", space)     # tìm byte 0 sau đó

        mode = data[i:space].decode()
        name = data[space+1:null].decode()
        raw  = data[null+1 : null+21]        # ĐÚNG 20 byte
        entries.append((mode, name, raw.hex()))

        i = null + 21                        # mục kế tiếp bắt đầu ngay đây
    return entries
```

**Lưu ý — vì sao phải quét bằng chỉ số thay vì `data.split(b"\0")`?** Vì 20
byte SHA là **nhị phân tuỳ ý** — nó hoàn toàn có thể chứa byte 0, chứa dấu
cách, chứa bất cứ thứ gì. `split` sẽ cắt nhầm ngay giữa một SHA. Định dạng
này chỉ đọc đúng được bằng cách bám theo cấu trúc: đọc tới `\0`, rồi nhảy
**đúng 20 byte**. Không đoán, không tách theo dấu.

Đây chính là kiểu bug chỉ xuất hiện với một trong 256 object — chạy tốt cả
tuần rồi đột nhiên hỏng. Viết đúng ngay từ đầu.

---

## 4.5. Hai lệnh CLI

```
tinigit write-tree                 # chụp thư mục làm việc, in SHA tree gốc
tinigit ls-tree <sha>              # liệt kê các mục của một tree
```

`ls-tree` in theo đúng định dạng Git thật, để so trực tiếp bằng `diff`:

```
<mode> <type> <sha>\t<name>
```

```bash
$ tinigit ls-tree 452af30b17e3031f77b6c3f06b0d123c7c28be54
100644 blob ce013625030ba8dba906f756967f9e9ca394464a	hello.txt
040000 tree 212c4fdae26c1d9b9ecee80ce328176151064663	src
```

Chú ý: `ls-tree` in `040000` (sáu ký tự, cho đẹp cột) trong khi trên đĩa là
`40000`. Việc "làm đẹp" này thuộc về tầng hiển thị, không được lẫn vào tầng
lưu trữ. `type` suy ra từ mode: `40000` → `tree`, còn lại → `blob`.

---

## 4.6. Kiểm chứng

### Lớp 1 — script nháp

`demo/scratch_tree.py`:

```python
import sys
sys.path.insert(0, "src")

from tinigit.repository import Repository
from tinigit import tree

repo = Repository.find(".")
sha = tree.write_tree(repo, repo.worktree)
print("tree gốc:", sha)
for mode, name, entry_sha in tree.read_tree(repo, sha):
    print(f"  {mode:>6} {entry_sha} {name}")
```

### Lớp 2 — đối chiếu với Git thật

Bài kiểm tra thật sự. Dựng một thư mục có đủ các bẫy ở mục 4.3:

```bash
mkdir /tmp/tree-lab && cd /tmp/tree-lab
git init -q && tinigit init

printf 'hello\n'      > hello.txt
mkdir src && printf 'print("hi")\n' > src/app.py
printf 'b\n'          > src.py          # bẫy thứ tự sắp xếp
printf 'c\n'          > srcZ            # bẫy thứ tự sắp xếp
printf '#!/bin/sh\n'  > run.sh && chmod +x run.sh      # bẫy mode 100755
mkdir rong                                              # bẫy thư mục rỗng

git add -A
$ git write-tree
a1b2c3...
$ tinigit write-tree
a1b2c3...                # PHẢI trùng
```

Nếu lệch, chẩn đoán theo thứ tự này:

| Triệu chứng | Nguyên nhân gần như chắc chắn |
|---|---|
| SHA lệch, số object bằng nhau | Sai thứ tự sắp xếp (bẫy 3) hoặc mode `040000` (bẫy 2) |
| Kho object phình to bất thường | Quên bỏ qua `.tinigit`/`.git` |
| SHA của tree lá đã lệch | SHA ghi ở dạng hex thay vì 20 byte thô (bẫy 1) |
| Chỉ lệch khi có thư mục rỗng | Đang tạo tree rỗng (bẫy 4) |

So chi tiết từng tầng, đi từ lá lên gốc — tree lá sai thì gốc chắc chắn sai:

```bash
diff <(git ls-tree $(git write-tree)) <(tinigit ls-tree $(tinigit write-tree))
```

### Lớp 3 — pytest

`tests/test_ch04_tree.py`:

```python
import subprocess
import os
from tinigit.repository import Repository
from tinigit import tree


def _make_repo(tmp_path):
    """Một thư mục làm việc giống hệt nhau cho cả git lẫn tinigit."""
    root = tmp_path / "r"
    (root / "src").mkdir(parents=True)
    (root / "hello.txt").write_bytes(b"hello\n")
    (root / "src" / "app.py").write_bytes(b'print("hi")\n')
    (root / "src.py").write_bytes(b"b\n")
    (root / "srcZ").write_bytes(b"c\n")
    return root


def test_write_tree_matches_real_git(tmp_path):
    root = _make_repo(tmp_path)
    repo = Repository.init(str(root))

    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    theirs = subprocess.run(
        ["git", "write-tree"], cwd=root, capture_output=True, text=True
    ).stdout.strip()

    assert tree.write_tree(repo, str(root)) == theirs


def test_roundtrip(tmp_path):
    root = _make_repo(tmp_path)
    repo = Repository.init(str(root))
    sha = tree.write_tree(repo, str(root))

    names = [name for _, name, _ in tree.read_tree(repo, sha)]
    assert names == ["hello.txt", "src.py", "src", "srcZ"]   # đúng thứ tự Git


def test_empty_dir_is_ignored(tmp_path):
    root = _make_repo(tmp_path)
    repo = Repository.init(str(root))
    before = tree.write_tree(repo, str(root))

    (root / "rong").mkdir()
    assert tree.write_tree(repo, str(root)) == before        # SHA không đổi


def test_gitdir_is_not_snapshotted(tmp_path):
    root = _make_repo(tmp_path)
    repo = Repository.init(str(root))
    sha = tree.write_tree(repo, str(root))

    assert ".tinigit" not in [name for _, name, _ in tree.read_tree(repo, sha)]
```

---

## 4.7. Đối chiếu Git thật

| Điểm | Git thật | tinigit |
|---|---|---|
| Nguồn dữ liệu của `write-tree` | Đọc từ **index** (`.git/index`) — tức chỉ những gì đã `git add` | Đọc thẳng **thư mục làm việc** |
| Mode hỗ trợ | `100644`, `100755`, `120000` (symlink), `160000` (submodule), `40000` | Ba mode đầu tiên trừ symlink |
| `.gitignore` | Có | Không |
| Thứ tự mục | Sắp theo tên, thư mục coi như có `/` ở cuối | Giống hệt — bắt buộc |
| `ls-tree -r` (đệ quy) | Có | Bài tập 4.4 |

Điểm khác biệt lớn nhất là dòng đầu tiên, và nó đáng nói kỹ: Git thật
**không bao giờ** chụp thẳng thư mục làm việc. `git add` ghi vào index, rồi
`write-tree` biến index thành tree. `tinigit` bỏ qua tầng index (xem
[Chương 1 mục 1.6](01-mo-hinh-object.md#16-cái-git-có-mà-tinigit-bỏ-qua)) và
chụp thẳng — nên trong bài đối chiếu ở trên, ta phải `git add -A` trước để
hai bên nhìn thấy cùng một tập file.

---

## Bài tập

**4.1 — `write_tree`.** Cài đặt theo pseudo-code mục 4.4. Tiêu chí nghiệm
thu: `test_write_tree_matches_real_git` xanh.

**4.2 — `read_tree`.** Cài đặt. Tiêu chí nghiệm thu: `test_roundtrip` xanh.

**4.3 — `tinigit write-tree` và `ls-tree`.** Nối dây vào CLI theo khuôn mẫu
`Repository.find(".")` + try/except của [Chương 2](02-repository.md#26-nối-dây-vào-cli).

**4.4 — `ls-tree -r`.** Thêm cờ đệ quy: thay vì in mục `tree`, đi vào trong
và in đường dẫn đầy đủ của mọi file lá:

```
100644 blob ce013625...	hello.txt
100644 blob b80e3222...	src/app.py
```

Hàm này sẽ được dùng lại ở [Chương 10 (diff)](10-diff.md) và
[Chương 13 (gc)](13-gc.md) — hãy tách nó thành một hàm dùng chung
`walk_tree(repo, sha, prefix="")` trả về `list[(path, mode, sha)]`, đừng nhét
logic vào tầng CLI.

**4.5 (Hiểu định dạng)** — Không chạy code, trả lời rồi mới kiểm chứng: một
tree có 3 mục, tên lần lượt dài 5, 3, 8 ký tự, mode đều là `100644`. `data`
của tree đó dài bao nhiêu byte?

**4.6 (Bẫy thứ tự)** — Cố tình sửa `write_tree` dùng `sorted(names)` thuần
tuý. Tạo thư mục chứa `src/`, `src.py`, `srcZ` và so với `git write-tree`.
Ghi lại: SHA lệch bao nhiêu mục? Rồi sửa lại cho đúng. Bài này để bạn **thấy**
bằng mắt vì sao quy tắc `/` tồn tại.

**4.7 (Nâng cao — `.tinigitignore`)** — Cho `write_tree` bỏ qua các mẫu đọc
từ file `.tinigitignore` ở gốc repo (chỉ cần hỗ trợ mẫu đơn giản như `*.pyc`,
`__pycache__/`). Gợi ý: `fnmatch.fnmatch` trong thư viện chuẩn.

---

## Tóm tắt

- Tree = danh sách `(mode, name, sha)` của **một** thư mục; đệ quy bằng cách
  trỏ tới tree khác. Một SHA gốc tóm tắt cả cây — đây là **Merkle tree**.
- Định dạng mục: `<mode> <name>\0<20 byte SHA thô>`, nối đuôi nhau, **không**
  có dấu phân cách.
- Bốn cái bẫy: **SHA 20 byte thô** (không hex), **mode `40000`** (không
  `040000`), **thứ tự sắp xếp có `/` cho thư mục**, **thư mục rỗng bị bỏ**.
- Đọc tree phải **quét theo chỉ số và nhảy đúng 20 byte** — tuyệt đối không
  `split(b"\0")`.
- `write_tree` chạy **bottom-up**: đệ quy xong mới ghép mục cha.
- Nhớ bỏ qua `.tinigit`/`.git`, nếu không kho object sẽ tự nuốt chính nó.
- Bài kiểm tra thật sự vẫn là một dòng: `git write-tree` ra cùng SHA.

---

[← Chương 3: Blob & kho object](03-blob-va-kho-object.md) | [Mục lục](MUC-LUC.md) | [Chương 5: Commit →](05-commit.md)
