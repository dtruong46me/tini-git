# Phụ lục B — Đối chiếu với Git thật

> Công cụ kiểm chứng chính của cả khoá học. Mỗi chương có một cách "chấm
> điểm" bằng chính `git`; trang này gom tất cả lại một chỗ.

---

## B.1. Vì sao đối chiếu được

Định dạng trên đĩa của `tinigit` được thiết kế để trùng với Git thật
([Phụ lục A](phu-luc-a-dac-ta.md)). Cộng thêm một chi tiết rất tiện: thư mục
dữ liệu tên `.tinigit`, không phải `.git` — nên **hai công cụ sống chung
trong một thư mục** mà không đụng nhau.

```bash
mkdir /tmp/lab && cd /tmp/lab
git init -q
tinigit init
# giờ có cả .git/ và .tinigit/, cùng nhìn vào một thư mục làm việc
```

---

## B.2. Lệnh plumbing của Git

Git có hai tầng lệnh. "Porcelain" là tầng cho người dùng (`add`, `commit`,
`push`). **"Plumbing"** là tầng thao tác thẳng vào mô hình object — và đó
chính là tầng `tinigit` mô phỏng.

| Lệnh plumbing | Trả lời câu hỏi | Đối chiếu với |
|---|---|---|
| `git hash-object <file>` | SHA của file này là gì? | `tinigit hash-object` ([Ch.3](03-blob-va-kho-object.md)) |
| `git cat-file -t <sha>` | Object này loại gì? | Bài tập 3.1 |
| `git cat-file -s <sha>` | Dài bao nhiêu byte? | Bài tập 3.1 |
| `git cat-file -p <sha>` | Nội dung là gì? | `tinigit cat-file -p` |
| `git write-tree` | Snapshot index thành tree | `tinigit write-tree` ([Ch.4](04-tree.md)) |
| `git cat-file tree <sha>` | Bytes **thô** của tree | Kiểm tra định dạng mục |
| `git ls-tree [-r] <sha>` | Tree này chứa gì? | `tinigit ls-tree` |
| `git commit-tree <tree> -m <msg>` | Tạo commit từ một tree | `write_commit` ([Ch.5](05-commit.md)) |
| `git rev-parse HEAD` | HEAD trỏ vào SHA nào? | `refs.resolve_head` ([Ch.6](06-head-va-refs.md)) |
| `git symbolic-ref HEAD` | HEAD bám nhánh nào? | `refs.read_head` |
| `git merge-base <a> <b>` | Tổ tiên chung gần nhất? | `merge.merge_base` ([Ch.11](11-merge.md)) |
| `git rev-list <sha>` | Liệt kê commit tổ tiên | `walk_commits` ([Ch.9](09-log.md)) |
| `git fsck` | Kho có hỏng không? | Bài tập 3.6, 13.3 |
| `git count-objects -v` | Có bao nhiêu object? | Kiểm tra `gc`, `push` |

Đọc `man git-<tên-lệnh>` cho lệnh nào bạn đang mô phỏng — trang man plumbing
của Git viết rất rõ về định dạng.

---

## B.3. Kịch bản đối chiếu theo chương

### Chương 3 — Blob

```bash
printf 'hello\n' > a.txt
head -c 10000 /dev/urandom > b.bin       # nhị phân
: > rong.txt                              # rỗng

for f in a.txt b.bin rong.txt; do
  echo "$f  $(git hash-object $f)  $(tinigit hash-object $f)"
done
```

Ba dòng, mỗi dòng hai SHA phải trùng nhau.

Xem bytes thật bên trong một object:

```bash
python3 -c "
import zlib, sys
print(zlib.decompress(open(sys.argv[1],'rb').read()))
" .git/objects/ce/013625030ba8dba906f756967f9e9ca394464a
# b'blob 6\x00hello\n'
```

### Chương 4 — Tree

```bash
git add -A
diff <(git write-tree) <(tinigit write-tree)          # phải rỗng
diff <(git ls-tree $(git write-tree)) <(tinigit ls-tree $(tinigit write-tree))
git cat-file tree $(git write-tree) | xxd             # xem 20 byte SHA thô
```

Thư mục đối chiếu nên chứa đủ các bẫy: một thư mục con, một file thực thi,
một thư mục rỗng, và bộ ba `src/` + `src.py` + `srcZ` để bắt lỗi thứ tự sắp
xếp.

### Chương 5 — Commit

Commit chứa timestamp nên phải **cố định mọi biến**:

```bash
TREE=$(tinigit write-tree)
GIT_AUTHOR_NAME=Alice GIT_AUTHOR_EMAIL=alice@example.com \
GIT_COMMITTER_NAME=Alice GIT_COMMITTER_EMAIL=alice@example.com \
GIT_AUTHOR_DATE="1700000000 +0700" GIT_COMMITTER_DATE="1700000000 +0700" \
git commit-tree $TREE -m "first"
```

So với `write_commit(repo, TREE, None, "Alice <alice@example.com>", "first",
when="1700000000 +0700")`.

### Chương 6–8 — HEAD, branch, checkout

```bash
cat .git/HEAD          ;  cat .tinigit/HEAD
ls .git/refs/heads/    ;  ls .tinigit/refs/heads/
cat .git/refs/heads/*  ;  cat .tinigit/refs/heads/*

git checkout --detach -q HEAD && cat .git/HEAD      # dạng detached
```

Cấu trúc và nội dung phải cùng dạng (SHA sẽ khác vì timestamp khác).

### Chương 9–10 — Log, diff

```bash
diff <(git log --oneline | cut -d' ' -f2-) \
     <(tinigit log --oneline | cut -d' ' -f2-)      # so message, bỏ sha

diff <(git diff HEAD~1 HEAD) <(tinigit diff $C1 $C2)
```

Git in thêm dòng `index abc..def 100644`; phần `@@` và các dòng `+`/`-` phải
trùng.

### Chương 11 — Merge

```bash
git merge-base master feature        # so với merge.merge_base
```

Rồi chạy song song cùng một kịch bản (rẽ nhánh, sửa hai chỗ khác nhau, merge)
bằng cả hai công cụ và so nội dung file sau merge, cùng số commit sau
fast-forward.

### Chương 12 — Remote

```bash
git count-objects -v                 # trước và sau push
find .tinigit/objects -type f | wc -l
```

Số object gửi đi phải đúng bằng phần chênh lệch, không hơn.

---

## B.4. Khi hai bên lệch nhau

Quy trình chẩn đoán, theo thứ tự:

**1. Đi từ dưới lên.** Blob sai thì tree chắc chắn sai, tree sai thì commit
chắc chắn sai. Đừng debug commit khi chưa chắc blob đúng.

**2. So bytes thô, không so bản đã "làm đẹp".**

```bash
git cat-file tree <sha> | xxd | head
python3 -c "import zlib; print(zlib.decompress(open('<path>','rb').read())[:200])"
```

`cat-file -p` in bản trang trí (`040000` thay vì `40000`) — nó che mất chính
cái lỗi bạn đang tìm.

**3. Bảng triệu chứng thường gặp:**

| Triệu chứng | Nguyên nhân |
|---|---|
| Blob lệch | Quên header, hoặc băm sau khi nén, hoặc thiếu `\0` |
| Blob đúng, tree lệch | Sai thứ tự sắp xếp; mode `040000`; SHA ghi dạng hex thay vì 20 byte thô |
| Tree đúng, commit lệch | Thiếu dòng trống; message thiếu `\n` cuối; sai định dạng timestamp |
| Chỉ lệch với vài file | File nhị phân (thiếu `1` trong `split(b"\0", 1)`), file rỗng, hoặc file thực thi |
| Kho phình to bất thường | Quên bỏ qua `.tinigit`/`.git` khi `write_tree` |
| Bytes file khác nhưng SHA trùng | **Không phải lỗi** — chỉ là mức nén zlib khác nhau |

**4. Rút gọn về trường hợp nhỏ nhất.** Một file, một byte. Gần như mọi lỗi
định dạng đều tái hiện được ở quy mô đó.

---

## B.5. Đọc mã nguồn Git thật

Khi muốn biết Git làm gì trong một trường hợp biên:

| File | Nội dung |
|---|---|
| `object-file.c` | `hash_object_file`, `write_loose_object` — đúng Chương 3 |
| `tree-walk.c` | Phân tích mục của tree — đúng Chương 4 |
| `commit.c` | Phân tích/ghi commit — đúng Chương 5 |
| `refs.c`, `refs/files-backend.c` | Ref và HEAD — đúng Chương 6 |
| `diff.c`, `xdiff/` | Diff — đúng Chương 10 |
| `merge-ort.c` | Chiến lược merge mặc định hiện nay — Chương 11 |
| `Documentation/gitformat-pack.txt` | Đặc tả packfile — Chương 14 |

Và tài liệu chính thức, chương "Git Internals" của Pro Git
(https://git-scm.com/book/en/v2) — bao trùm gần đúng nội dung Chương 1–9 của
khoá học này.

---

[← Phụ lục A: Đặc tả](phu-luc-a-dac-ta.md) | [Mục lục](MUC-LUC.md) | [Phụ lục C: Xuất bản →](phu-luc-c-xuat-ban.md)
