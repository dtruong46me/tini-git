# Phụ lục A — Đặc tả: định dạng byte và đối số CLI

> Trang tra cứu. Các chương giải thích *vì sao*; trang này định nghĩa
> *chính xác là gì*. Mở ra khi đang cài đặt và cần con số cụ thể.
>
> Mỗi mục ghi rõ chương đã xây dựng nó, để quay lại đọc phần giải thích.

---

## A.1. Cấu trúc thư mục

**[Chương 2](02-repository.md).**

```
<worktree>/.tinigit/
├── HEAD                        # symbolic ref hoặc SHA thô — xem A.5
├── objects/                    # kho content-addressable — xem A.2
│   └── <2 hex>/<38 hex>
└── refs/
    └── heads/                  # mỗi nhánh một file chứa một commit SHA
```

- `Repository(worktree)` lưu `worktree = os.path.abspath(worktree)`;
  `gitdir = worktree/.tinigit`.
- `Repository.init(path)` raise nếu `.tinigit` đã tồn tại.
- `Repository.find(path)` đi ngược lên tìm **thư mục** `.tinigit` (không phải
  file); raise khi tới gốc filesystem.

Các đường dẫn thêm về sau: `.tinigit/MERGE_HEAD` ([Chương 11](11-merge.md)),
`.tinigit/refs/remotes/<remote>/<nhánh>` ([Chương 12](12-remote.md)),
`.tinigit/objects/pack/` ([Chương 14](14-packfile.md)).

---

## A.2. Định dạng object (blob / tree / commit)

**[Chương 3](03-blob-va-kho-object.md).**

Cả ba loại dùng chung một cách mã hoá:

```
zlib.compress(f"{obj_type} {len(data)}\0".encode() + data)
```

- `obj_type` ∈ `blob` | `tree` | `commit`.
- SHA-1 làm địa chỉ được tính trên **header + data CHƯA nén**.
- Lưu tại `objects/<sha[:2]>/<sha[2:]>`.
- Trùng khớp định dạng loose object của Git thật. Mức nén **không** ảnh hưởng
  tới SHA (Git dùng level 1, Python mặc định level 6 — bytes file khác nhau,
  hoàn toàn hợp lệ).

```python
hash_object(data: bytes, obj_type: str) -> str            # sha, không đụng đĩa
write_object(repo, data: bytes, obj_type: str) -> str      # ghi, trả sha
read_object(repo, sha: str) -> tuple[str, bytes]           # (obj_type, data)
```

---

## A.3. Định dạng mục của tree

**[Chương 4](04-tree.md).**

`data` của một tree object = các mục nối đuôi nhau, sắp theo tên:

```
<mode> <name>\0<20 byte SHA-1 thô>
```

- `mode` là chuỗi octal: `100644` (file thường), `100755` (file thực thi),
  `40000` (thư mục — **không** phải `040000`).
- `name` là tên file/thư mục, không chứa dấu phân cách đường dẫn.
- SHA lưu ở dạng **20 byte thô**, không phải 40 ký tự hex. Đây là **chỗ duy
  nhất** trong toàn bộ định dạng dùng dạng nhị phân.
- **Khoá sắp xếp**: `name`, và với thư mục thì là `name + "/"`. Nên
  `src.py` < `src` (tức `src/`) < `srcZ`.
- Thư mục rỗng **không** sinh ra mục nào.

```python
write_tree(repo, path: str) -> str                            # đệ quy, trả sha
read_tree(repo, sha: str) -> list[tuple[str, str, str]]        # [(mode, name, sha_hex)]
```

---

## A.4. Định dạng commit

**[Chương 5](05-commit.md).**

`data` là văn bản UTF-8:

```
tree <40 hex>
parent <40 hex>                   # không có ở commit đầu tiên; LẶP LẠI khi merge
author <tên> <email> <unix-ts> <lệch-múi-giờ>
committer <tên> <email> <unix-ts> <lệch-múi-giờ>

<message, có thể nhiều dòng, kết thúc bằng \n>
```

- **Đúng một** dòng trống ngăn header với message.
- SHA ở đây là **hex 40 ký tự** (khác tree).
- Chữ ký người: `Alice <alice@example.com> 1700000000 +0700` — timestamp là
  UTC tuyệt đối, phần lệch múi giờ đúng 5 ký tự.

```python
write_commit(repo, tree_sha, parents, author, message, when=None) -> str
read_commit(repo, sha) -> dict     # {"tree", "parents": list, "author",
                                   #  "committer", "message"}
```

---

## A.5. Refs và HEAD

**[Chương 6](06-head-va-refs.md).** File `HEAD` đã được `init` tạo từ
[Chương 2](02-repository.md).

`.tinigit/HEAD` là đúng một trong hai dạng:

```
ref: refs/heads/<tên nhánh>\n     # bình thường — HEAD bám theo một nhánh
<40 hex>\n                        # detached — HEAD trỏ thẳng vào một commit
```

`.tinigit/refs/heads/<tên>` chứa đúng một SHA hex 40 ký tự, kết thúc bằng
`\n`. Tạo/xoá nhánh = tạo/xoá file này; không có metadata nào khác.

Trạng thái **unborn**: `HEAD` ở dạng `ref:` nhưng file ref chưa tồn tại — hợp
lệ, nghĩa là chưa có commit nào.

Quy ước nội bộ: mọi API nhận **đường dẫn ref đầy đủ** (`refs/heads/master`);
tên trần (`master`) chỉ tồn tại ở tầng CLI.

---

## A.6. Bảng lệnh CLI

Mã thoát: `0` khi thành công, `1` khi lỗi (thông báo ra **stderr**).

| Lệnh | Đối số | Chương | Hành vi |
|---|---|---|---|
| `tinigit init [path]` | `path` tuỳ chọn, mặc định `.` | [Ch.2](02-repository.md) | Tạo `.tinigit/`; lỗi nếu đã tồn tại |
| `tinigit hash-object <file>` | bắt buộc | [Ch.3](03-blob-va-kho-object.md) | Ghi nội dung `file` thành blob, in SHA |
| `tinigit cat-file -p <sha>` | bắt buộc | [Ch.3](03-blob-va-kho-object.md) | In nội dung đã giải mã của object |
| `tinigit status` | không | [Ch.6](06-head-va-refs.md) | `On branch <tên>` / `No commits yet` / `HEAD detached at <sha>` |
| `tinigit write-tree` | không | [Ch.4](04-tree.md) | Chụp thư mục làm việc thành tree, in SHA |
| `tinigit ls-tree [-r] <sha>` | `sha` bắt buộc | [Ch.4](04-tree.md) | In `<mode> <type> <sha>\t<name>` mỗi mục |
| `tinigit commit -m <msg>` | `-m` bắt buộc | [Ch.5](05-commit.md) | Ghi tree + commit, cập nhật ref nhánh hiện tại |
| `tinigit branch` | không | [Ch.7](07-branch.md) | Liệt kê nhánh, `*` đánh dấu nhánh hiện tại |
| `tinigit branch <tên>` | | [Ch.7](07-branch.md) | Tạo nhánh tại commit hiện tại |
| `tinigit branch -d <tên>` | | [Ch.7](07-branch.md) | Xoá nhánh |
| `tinigit checkout <nhánh\|sha>` | `--force` | [Ch.8](08-checkout.md) | Khôi phục worktree, cập nhật HEAD |
| `tinigit checkout -b <tên>` | | [Ch.8](08-checkout.md) | Tạo nhánh rồi chuyển sang |
| `tinigit log [--oneline] [-n N]` | | [Ch.9](09-log.md) | Đi ngược `parent` từ HEAD |
| `tinigit diff [<sha1> [<sha2>]]` | | [Ch.10](10-diff.md) | Unified diff giữa hai ảnh chụp |
| `tinigit merge <nhánh>` | bắt buộc | [Ch.11](11-merge.md) | Merge ba chiều; conflict marker khi xung đột |
| `tinigit push <đường-dẫn>` | bắt buộc | [Ch.12](12-remote.md) | Chép object thiếu, cập nhật ref remote |
| `tinigit pull <đường-dẫn>` | bắt buộc | [Ch.12](12-remote.md) | Lấy object về, fast-forward hoặc merge |
| `tinigit gc [--dry-run]` | | [Ch.13](13-gc.md) | Xoá object không với tới được từ ref nào |

---

## A.7. Bảng tra nhanh: dạng dữ liệu

Bảng này tồn tại vì đây là nguồn lỗi số một của cả dự án.

| Ở đâu | SHA ở dạng | Nén? | Có header? |
|---|---|---|---|
| Tên file trong `objects/` | hex 40 (chẻ 2/38) | — | — |
| Nội dung file object | — | **Có** (zlib) | **Có** |
| Dữ liệu đem đi băm | — | **Không** | **Có** |
| Mục của tree | **20 byte thô** | (nằm trong data của tree) | — |
| Dòng `tree`/`parent` của commit | hex 40 | | |
| File `refs/heads/*` | hex 40 + `\n` | Không | Không |
| File `HEAD` | hex 40 + `\n`, hoặc `ref: ...` | Không | Không |
| Output CLI | hex 40 (hoặc 7 với `--oneline`) | | |

---

[Mục lục](MUC-LUC.md) | [Phụ lục B: Đối chiếu Git thật →](phu-luc-b-doi-chieu-git.md)
