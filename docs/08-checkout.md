# Chương 8 — Checkout: dựng lại thư mục từ một tree

> **Mục tiêu**: đi ngược chiều với [Chương 4](04-tree.md) — từ một SHA, viết
> lại toàn bộ thư mục làm việc ra đĩa; và chuyển HEAD sang nhánh khác.
>
> **Thời lượng**: ~2.5 giờ
> **Bạn sẽ viết**: `src/tinigit/checkout.py`, lệnh `tinigit checkout`
> **Yêu cầu trước**: [Chương 7](07-branch.md)

---

## 8.1. Câu hỏi mở đầu

Đây là chương **nguy hiểm nhất** của khoá học: lần đầu tiên `tinigit` **xoá
file của bạn**. Mọi chương trước chỉ ghi thêm vào `.tinigit/`; chương này
ghi đè lên thư mục làm việc.

- Vì sao `git checkout` **từ chối** chuyển nhánh khi bạn có thay đổi chưa
  commit?
- Chuyển nhánh xong, những file chỉ có ở nhánh cũ đi đâu?
- Vì sao checkout một repo 1GB lại nhanh, trong khi phải ghi lại toàn bộ
  file?

---

## 8.2. Hai việc, đừng trộn lẫn

`checkout` làm **hai** việc độc lập, và tách bạch chúng trong đầu là chìa
khoá để không viết ra một mớ bòng bong:

```
tinigit checkout <đích>
    │
    ├── 1. KHÔI PHỤC: <đích> → commit → tree → ghi ra thư mục làm việc
    │
    └── 2. DI CHUYỂN CON TRỎ: cập nhật HEAD
             ├── đích là tên nhánh → HEAD = "ref: refs/heads/<tên>"   (attached)
             └── đích là SHA       → HEAD = "<sha>"                   (detached)
```

Việc 1 đụng vào file của người dùng. Việc 2 chỉ ghi 40 byte vào `.tinigit/`.
Viết chúng thành hai hàm riêng.

### Giải mã đích đến

```
resolve_target(repo, target):
    nếu tồn tại refs/heads/<target>:
        return (sha của ref đó, "branch")
    nếu target trông giống SHA (40 hex, và object tồn tại):
        return (target, "detached")
    raise "không tìm thấy nhánh hay commit '<target>'"
```

**Thứ tự kiểm tra quan trọng: nhánh trước, SHA sau.** Nếu ai đó đặt tên nhánh
là một chuỗi hex, ưu tiên hiểu là nhánh — đúng như Git thật (và đó là lý do
Git có cú pháp `--` để tách bạch khi nhập nhằng).

---

## 8.3. Khôi phục thư mục làm việc

Đây là phần đáng sợ. Thuật toán ngây thơ:

```
restore(repo, tree_sha, path):
    1. xoá SẠCH mọi thứ trong path, TRỪ .tinigit/
    2. write_tree_to_disk(repo, tree_sha, path)
```

```
write_tree_to_disk(repo, tree_sha, path):
    cho mỗi (mode, name, sha) trong read_tree(repo, tree_sha):
        target = path/name
        nếu mode == "40000":
            tạo thư mục target
            write_tree_to_disk(repo, sha, target)        # đệ quy
        ngược lại:
            (_, data) = read_object(repo, sha)
            ghi data ra target ở chế độ nhị phân
            nếu mode == "100755":  chmod +x target
```

### Bốn cái bẫy chết người

**1. Quên loại trừ `.tinigit/`.** Bước 1 sẽ xoá luôn kho object, và bước 2 sẽ
không đọc lại được gì nữa. Bạn vừa xoá toàn bộ lịch sử bằng một lệnh
`checkout`. Hãy viết dòng loại trừ đó **trước tiên**, trước cả khi viết vòng
lặp xoá.

**2. Thử nghiệm ngay trên repo thật.** Đừng. Dùng `/tmp/checkout-lab` với vài
file rác. Chương này là chương duy nhất trong khoá học có thể làm bạn mất dữ
liệu thật.

**3. Không kiểm tra thay đổi chưa commit.** Đây là đáp án câu hỏi đầu tiên ở
mục 8.1: file bạn vừa sửa mà chưa commit **không nằm trong bất kỳ commit
nào** — xoá đi là mất vĩnh viễn, không cách nào cứu. Git thật vì thế từ chối
chuyển nhánh và bắt bạn commit hoặc stash trước.

`tinigit` chưa có `diff` (Chương 10) nên chưa phát hiện được chuyện đó một
cách đàng hoàng. Giải pháp cho chương này: **thêm cờ `--force` và từ chối
chạy nếu không có nó**, kèm thông báo trung thực:

```
$ tinigit checkout feature
Error: checkout overwrites the working directory.
Commit your changes first, or re-run with --force.
```

Thà bắt gõ thêm một cờ còn hơn âm thầm nuốt mất công việc của người dùng.
Bài tập 8.5 sẽ nâng cấp thành kiểm tra thật sau khi có Chương 10.

**4. Thư mục rỗng còn sót lại.** Sau khi xoá file, các thư mục rỗng vẫn nằm
đó. Vì tree không lưu thư mục rỗng
([Chương 4 bẫy 4](04-tree.md#43-định-dạng-nơi-mọi-người-sai-lần-đầu)), thư
mục chỉ có ở nhánh cũ sẽ **không** bị dọn nếu bạn chỉ xoá file. Đáp án câu
hỏi thứ hai: file thì biến mất (chúng vẫn còn trong object của commit cũ),
còn thư mục rỗng thì rác lại. Nhớ `os.rmdir` các thư mục rỗng, từ trong ra
ngoài.

### Về hiệu năng

Đáp án câu hỏi thứ ba: thuật toán ở trên (xoá sạch rồi ghi lại) là
**O(toàn bộ dự án)** cho mỗi lần checkout. Git thật thông minh hơn: nó so
tree cũ với tree mới và **chỉ chạm vào những file thật sự khác nhau** —
thường là vài file trong hàng nghìn. Nhờ vậy chuyển nhánh gần như tức thời.

Cách so hai tree chính là nội dung [Chương 10](10-diff.md), và nâng cấp
`checkout` thành "chỉ ghi phần khác" là bài tập 10.6. Ở chương này, cứ làm
cách ngây thơ trước — đúng trước, nhanh sau.

---

## 8.4. `checkout -b`

```bash
tinigit checkout -b feature        # = branch feature + checkout feature
```

Chỉ là ghép hai thứ đã có: gọi `branch.create_branch` rồi gọi chính
`checkout`. Không có logic mới. Nhưng chú ý thứ tự và tính nguyên tử: nếu
`create_branch` thành công mà `checkout` thất bại, bạn để lại một nhánh mới
mà HEAD vẫn ở chỗ cũ — trạng thái khó hiểu. Kiểm tra điều kiện của **cả hai**
việc trước, rồi mới thực hiện.

---

## 8.5. Kiểm chứng

```bash
mkdir /tmp/checkout-lab && cd /tmp/checkout-lab && tinigit init

printf 'v1\n' > a.txt
mkdir src && printf 'x\n' > src/x.txt
tinigit commit -m "first"
tinigit branch feature

printf 'v2\n' > a.txt
printf 'chi co o master\n' > only-master.txt
tinigit commit -m "second on master"

$ tinigit checkout feature --force
Switched to branch 'feature'

$ cat a.txt
v1                              # đã lùi về nội dung cũ
$ ls
a.txt  src                      # only-master.txt đã biến mất
$ cat .tinigit/HEAD
ref: refs/heads/feature

$ tinigit checkout master --force
Switched to branch 'master'
$ cat a.txt
v2
$ ls
a.txt  only-master.txt  src     # quay lại đầy đủ
```

Detached HEAD:

```bash
$ FIRST=$(tinigit log | grep ^commit | tail -1 | cut -d' ' -f2)
$ tinigit checkout $FIRST --force
Note: switching to '<sha>'. You are in 'detached HEAD' state.

$ tinigit status
HEAD detached at a1b2c3d
$ cat .tinigit/HEAD
a1b2c3d...                      # SHA trần, không có "ref:"
```

### pytest

`tests/test_ch08_checkout.py`:

```python
import os
from tinigit.repository import Repository
from tinigit import refs, tree, commit, branch, checkout


def test_restore_recreates_files(tmp_path):
    root = tmp_path / "r"
    (root / "src").mkdir(parents=True)
    (root / "a.txt").write_bytes(b"v1\n")
    (root / "src" / "x.txt").write_bytes(b"x\n")
    repo = Repository.init(str(root))

    tree_sha = tree.write_tree(repo, str(root))

    (root / "a.txt").write_bytes(b"HONG\n")
    os.remove(root / "src" / "x.txt")

    checkout.restore_worktree(repo, tree_sha)

    assert (root / "a.txt").read_bytes() == b"v1\n"
    assert (root / "src" / "x.txt").read_bytes() == b"x\n"


def test_gitdir_survives_checkout(tmp_path):
    """Bẫy số 1: KHÔNG được xoá .tinigit/"""
    root = tmp_path / "r"
    root.mkdir()
    (root / "a.txt").write_bytes(b"v1\n")
    repo = Repository.init(str(root))

    tree_sha = tree.write_tree(repo, str(root))
    checkout.restore_worktree(repo, tree_sha)

    assert os.path.isdir(repo.gitdir_path("objects"))
    assert os.path.exists(repo.gitdir_path("HEAD"))


def test_files_not_in_target_are_removed(tmp_path):
    root = tmp_path / "r"
    root.mkdir()
    (root / "a.txt").write_bytes(b"v1\n")
    repo = Repository.init(str(root))
    tree_sha = tree.write_tree(repo, str(root))

    (root / "them.txt").write_bytes(b"thua\n")
    checkout.restore_worktree(repo, tree_sha)

    assert not (root / "them.txt").exists()


def test_executable_bit_is_restored(tmp_path):
    root = tmp_path / "r"
    root.mkdir()
    script = root / "run.sh"
    script.write_bytes(b"#!/bin/sh\n")
    os.chmod(script, 0o755)
    repo = Repository.init(str(root))
    tree_sha = tree.write_tree(repo, str(root))

    os.chmod(script, 0o644)
    checkout.restore_worktree(repo, tree_sha)

    assert os.access(script, os.X_OK)


def test_checkout_branch_updates_head(tmp_path):
    ...   # bài tập 8.4
```

---

## 8.6. Đối chiếu Git thật

| Điểm | Git thật | tinigit |
|---|---|---|
| Chiến lược | So tree cũ/mới, chỉ chạm file khác nhau | Xoá sạch rồi ghi lại |
| An toàn | Từ chối nếu có thay đổi chưa commit (dùng index) | Bắt buộc `--force` (tạm) |
| Lệnh | `git switch` (nhánh) / `git restore` (file) tách riêng từ v2.23 | Một lệnh `checkout` |
| Checkout một file | `git checkout <commit> -- <path>` | Bài tập 8.6 |
| Detached | Cảnh báo dài kèm hướng dẫn | Một dòng note |
| `.gitignore` | File bị ignore không bị đụng tới | Không có khái niệm ignore → **bị xoá**. Cẩn thận với `.venv/`, `node_modules/` |

Dòng cuối đáng để dừng lại: chạy `tinigit checkout` trong một thư mục có
`.venv/` sẽ xoá luôn môi trường ảo của bạn. Lý do nữa để chỉ thử nghiệm
trong `/tmp`.

---

## Bài tập

**8.1 — `restore_worktree(repo, tree_sha)`.** Cài đặt, có loại trừ
`.tinigit/`. Viết dòng loại trừ trước tiên.

**8.2 — Dọn thư mục rỗng** sau khi khôi phục.

**8.3 — `resolve_target`** với đúng thứ tự nhánh-trước-SHA-sau.

**8.4 — `tinigit checkout <đích>`** với đầy đủ: cập nhật HEAD (symbolic hay
detached), thông báo `Switched to branch 'x'` / note về detached, và cờ
`--force`.

**8.5 — `checkout -b <tên>`**, kiểm tra điều kiện của cả hai việc trước khi
thực hiện.

**8.6 — Khôi phục một file (làm sau Chương 10).** `tinigit checkout <sha> --
<path>`: chỉ ghi đè đúng một file, không đụng tới HEAD hay phần còn lại.

**8.7 (Hiểu mô hình)** — Không chạy code, trả lời rồi kiểm chứng: bạn đang ở
detached HEAD tại C1, commit thành C9, rồi `checkout master`. C9 còn trong
`objects/` không? Làm sao quay lại được nó? Nếu bạn **không** ghi lại SHA thì
sao? (Đây chính là lý do reflog tồn tại — bài tập 6.6.)

**8.8 (Nâng cao)** — Trước khi xoá bất cứ thứ gì, hãy kiểm tra: có file nào
trong thư mục làm việc **khác** với nội dung trong tree đích **và** khác với
nội dung trong tree hiện tại không? Nếu có, từ chối. Đây là phiên bản trung
thực của `--force`, và nó cần đúng những gì bạn sắp học ở
[Chương 10](10-diff.md).

---

## Tóm tắt

- `checkout` = **khôi phục thư mục** + **dời HEAD**. Hai việc độc lập, hai
  hàm riêng.
- Giải mã đích: **nhánh trước, SHA sau**. Nhánh → HEAD symbolic; SHA → HEAD
  detached.
- Bẫy số một: **loại trừ `.tinigit/`** khi dọn thư mục làm việc. Viết dòng đó
  trước tiên.
- Thay đổi chưa commit **không nằm trong object nào** → ghi đè là mất vĩnh
  viễn. Đó là toàn bộ lý do Git khó tính khi chuyển nhánh.
- Tree không lưu thư mục rỗng → phải tự dọn thư mục rỗng còn sót.
- Cách ngây thơ (xoá sạch + ghi lại) đúng nhưng chậm; Git chỉ chạm file khác
  nhau. Nâng cấp sau Chương 10.
- Chỉ thử nghiệm trong `/tmp`. Chương này xoá file thật.

---

[← Chương 7: Branch](07-branch.md) | [Mục lục](MUC-LUC.md) | [Chương 9: Log →](09-log.md)
