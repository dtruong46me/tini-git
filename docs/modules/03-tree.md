# Module 03 — Tree (`src/tinigit/tree.py`)

## 1. Tổng quan

- **File:** `src/tinigit/tree.py`
- **Phase:** [Phase 3 — Tree](../PLAN.md#phase-3--tree)
- **Vai trò:** biến một **thư mục** trên đĩa thành một object duy nhất —
  danh sách có thứ tự các entry `(mode, name, sha)`, mỗi entry trỏ tới một
  blob (file) hoặc một tree khác (thư mục con). Đây là bước nối tiếp
  [`objects.py`](02-objects.md): `objects.py` biết cách lưu *một chuỗi
  byte*, còn `tree.py` biết cách biến *một cây thư mục* thành chuỗi byte đó.

## 2. Tại sao cần module này

[`objects.py`](02-objects.md) (Phase 2) cho phép lưu nội dung của **một
file** làm blob. Nhưng một snapshot thực sự của dự án không phải một file —
nó là cả một cây thư mục: nhiều file, nhiều thư mục con lồng nhau. Nếu không
có tree, mỗi commit sẽ phải liệt kê hàng trăm blob SHA rời rạc, không biết
file nào thuộc thư mục nào.

`tree.py` giải quyết đúng vấn đề đó bằng cách áp dụng lại chính ý tưởng CAS
(content-addressable storage) ở [ARCHITECTURE.md mục 2](../ARCHITECTURE.md#2-tree--a-directory-snapshot):
một tree cũng chỉ là "dữ liệu" được băm và lưu qua `objects.write_object` —
nó không cần một cơ chế lưu trữ riêng, chỉ cần một cách *mã hoá* riêng.

Vì tree trỏ vào tree khác, một cây thư mục lồng nhau bất kỳ độ sâu nào cuối
cùng chỉ cần **một SHA duy nhất** (SHA của tree gốc) để mô tả toàn bộ trạng
thái làm việc tại một thời điểm — đây chính là thứ Phase 4 (`commit.py`) sẽ
gắn vào mỗi commit.

## 3. Giải thích chi tiết

### 3.1. Một tree là gì, ở dạng bytes

```
data của một tree object = nối liền nhiều entry, mỗi entry:

    <mode> <name> \0 <20 byte raw SHA-1>
     ↑      ↑          ↑
     |      |          └─ SHA của blob (nếu là file) hoặc tree con (nếu là thư mục)
     |      └─ tên file/thư mục, KHÔNG chứa dấu "/"
     └─ "100644" (file) hoặc "40000" (thư mục con)
```

So với header object ở [02-objects.md §3.2](02-objects.md#32-định-dạng-object--pseudo-code)
(`f"{type} {len}\0"` rồi mới tới data), tree chỉ khác ở **data bên trong**:
đây là data của một object kiểu `"tree"`, vẫn được `write_object`/`read_object`
băm và lưu y hệt cách một blob được lưu. `tree.py` không tự đụng tới `zlib`
hay SHA-1 — nó chỉ *lắp ráp* `data`, rồi giao lại cho `objects.py`.

Điểm khác biệt duy nhất so với mọi SHA khác trong dự án (branch, HEAD, CLI
output): SHA trong một tree entry là **20 byte nhị phân thô**, không phải 40
ký tự hex — xem [SPEC.md §3](../SPEC.md#3-tree-entry-format).

### 3.2. `write_tree` — luồng đệ quy

```
                     thư mục trên đĩa
                    (vd: worktree gốc)
                           │
                           ▼
              ┌─────────────────────────┐
              │   với mỗi entry trong    │
              │   thư mục (bỏ .tinigit)  │
              └────────────┬─────────────┘
                            │
              ┌─────────────┴─────────────┐
              ▼                            ▼
         là thư mục con?               là file?
              │                            │
   gọi write_tree() ĐỆ QUY        write_object(data, "blob")
   trên chính nó -> sha              -> sha
   mode = "40000"                    mode = "100644"
              │                            │
              └─────────────┬──────────────┘
                            ▼
              entries.append((mode, name, sha))
                            │
                            ▼
              sắp xếp entries theo tên (§3.3)
                            │
                            ▼
              nối tất cả entry thành `data`
                            │
                            ▼
              write_object(data, "tree") -> sha tree
```

Đệ quy dừng tự nhiên ở các thư mục lá (không còn thư mục con) — không cần
điều kiện dừng tường minh, vì `os.listdir` của một thư mục lá chỉ trả về
file.

### 3.3. Vì sao phải sắp xếp entries theo tên

Git yêu cầu entries trong tree phải được sắp xếp — không phải để đẹp, mà để
**cùng một thư mục luôn cho cùng một SHA**, bất kể hệ điều hành liệt kê file
theo thứ tự nào (`os.listdir` không đảm bảo thứ tự). Nếu không sort, cùng
một thư mục có thể ra hai tree SHA khác nhau giữa hai lần chạy — phá vỡ tính
content-addressable.

Có một chi tiết dễ bỏ sót: Git không sort theo tên thuần tuý, mà coi tên thư
mục như thể có thêm dấu `/` ở cuối khi so sánh:

```
So sánh thường (sai):        So sánh kiểu git (đúng):
  "foo"                         "foo/"      (thư mục "foo")
  "foo.txt"                     "foo.txt"
  "foo/"      (thư mục "foo")

  -> "foo" < "foo.txt" < "foo/"   -> "foo.txt" < "foo/"
     (thư mục lẫn giữa các file)     (thư mục "foo" luôn đứng đúng vị trí
                                      như thể nó là "foo/", không phải "foo")
```

Không áp dụng quy tắc này sẽ khiến tree SHA lệch khỏi `git write-tree` thật
trong đúng trường hợp một tên file là tiền tố của một tên thư mục khác (hoặc
ngược lại) — một lỗi khó phát hiện nếu bộ dữ liệu test không tình cờ có case
này.

### 3.4. `read_tree` — parse ngược lại

```
read_tree(repo, sha):
    (_, data) = read_object(repo, sha)   // tái dùng nguyên xi Phase 2

    entries = []
    con trỏ i = 0
    LẶP tới khi hết data:
        tìm dấu cách đầu tiên từ i     -> mode = data[i : dấu_cách]
        tìm byte \0 tiếp theo          -> name = data[dấu_cách+1 : \0]
        20 byte kế tiếp sau \0         -> sha  = 20 byte đó, đổi ra hex
        entries.append((mode, name, sha))
        i = vị trí ngay sau 20 byte sha vừa đọc

    return entries
```

`read_tree` không đệ quy vào các tree con — nó chỉ đọc **một lớp** entry.
Muốn xem toàn bộ cây, gọi `read_tree` lại trên sha của mỗi entry có
`mode == "40000"`, đúng như `tinigit ls-tree` (không đệ quy) và `git ls-tree
-r` (đệ quy) khác nhau ở chỗ này.

### 3.5. Bảng chữ ký hàm

| Hàm | Tham số | Trả về | Đệ quy? |
|---|---|---|---|
| `write_tree` | `repo`, `path: str` | `sha: str` (40 hex, tree gốc) | Có — vào từng thư mục con |
| `read_tree` | `repo`, `sha: str` | `list[(mode, name, sha)]` | Không — chỉ một lớp |

### 3.6. CLI: `write-tree` và `ls-tree`

```
tinigit write-tree:
    repo = Repository.find(".")
    sha  = write_tree(repo, repo.worktree)
    in ra sha

tinigit ls-tree <sha>:
    repo = Repository.find(".")
    entries = read_tree(repo, sha)
    với mỗi (mode, name, entry_sha) trong entries:
        obj_type = "tree" nếu mode == "40000" ngược lại "blob"
        in ra: "{mode} {obj_type} {entry_sha}\t{name}"
```

Định dạng dòng in của `ls-tree` (`<mode> <type> <sha>\t<name>`) khớp với
`git ls-tree` thật — xem [SPEC.md §6](../SPEC.md#6-cli-commands).

## 4. Các quyết định thiết kế đáng chú ý

- **Bỏ qua `.tinigit/` khi duyệt thư mục** — đây là thư mục nội bộ của
  chính tinigit, không phải nội dung dự án; nếu không loại trừ, mỗi lần
  `write-tree` sẽ tự chụp cả object store của chính nó vào trong chính nó.
- **Không phân biệt file thường/executable** — mọi file đều dùng mode
  `"100644"`, bỏ qua bit executable (`"100755"`) dù SPEC.md có định nghĩa
  mode này. Đây là lựa chọn cố ý theo
  [PRD.md § Non-goals](../PRD.md#non-goals) ("No Windows/POSIX permission-bit
  fidelity") — Windows không có khái niệm executable bit kiểu POSIX, và việc
  dò mode chính xác trên mọi hệ điều hành không phục vụ mục tiêu học tập của
  phase này.
- **Không có `.gitignore`** — `write_tree` chụp toàn bộ thư mục (trừ
  `.tinigit/`), không lọc file nào khác. Nằm ngoài phạm vi dự án.
- **`read_tree` cố tình không đệ quy** — giữ đối xứng với chính cách một
  tree object được lưu (một lớp entry phẳng); đệ quy toàn cây là việc của
  tầng gọi nó (ví dụ Phase 7 checkout khi cần phục hồi toàn bộ working
  directory), không phải trách nhiệm của hàm đọc một object.

## 5. Liên hệ với phần tiếp theo

- **Phase 4** (`commit.py`) sẽ gọi `write_tree(repo, repo.worktree)` để lấy
  SHA tree gốc, ghi vào dòng `tree <sha>` của mỗi commit — xem
  [SPEC.md §4](../SPEC.md#4-commit-format).
- **Phase 7** (`checkout`) sẽ gọi `read_tree` đệ quy từ tree gốc của một
  commit để phục hồi toàn bộ working directory từ object store — ứng dụng
  trực tiếp của việc `read_tree` chỉ đọc một lớp: tầng checkout tự đệ quy
  theo nhu cầu của nó.
- **Phase 9** (`diff`) sẽ đi qua hai tree song song (không đệ quy trọn cây
  cùng lúc, mà so từng entry một) để tìm file thêm/xoá/sửa.

## 6. Tham khảo

- Mã nguồn: `src/tinigit/tree.py`
- CLI: `src/tinigit/cli.py` (`write-tree`, `ls-tree`)
- Mô hình tổng thể: [ARCHITECTURE.md mục 2](../ARCHITECTURE.md#2-tree--a-directory-snapshot)
- Đặc tả chi tiết: [SPEC.md mục 3](../SPEC.md#3-tree-entry-format)
- Roadmap & trạng thái: [PLAN.md Phase 3](../PLAN.md#phase-3--tree)
