# Module 02 — Objects (`src/tinigit/objects.py`)

## 1. Tổng quan

- **File:** `src/tinigit/objects.py`
- **Phase:** [Phase 2 — Hash-Object & Blob](../PLAN.md#phase-2--hash-object--blob)
- **Vai trò:** biến bất kỳ chuỗi byte nào thành một **object** được định
  danh bằng SHA-1 của chính nội dung nó, và lưu/đọc object đó trong
  `.tinigit/objects/`. Đây là tầng lưu trữ nền tảng mà tree (Phase 3) và
  commit (Phase 4) sẽ xây dựng lên trên.
- File hiện tại mới chỉ có **skeleton** — chữ ký hàm, type annotation,
  docstring; phần thân (`raise NotImplementedError`) để tự cài đặt. Tài liệu
  này mô tả *thiết kế cần đạt được*, không phải code đã chạy.

## 2. Tại sao cần module này

[`repository.py`](01-repository.md) (Phase 1) chỉ trả lời "repo nằm ở đâu"
— nó biết `.tinigit/objects/` tồn tại nhưng không biết cách đặt gì vào đó.
`objects.py` lấp khoảng trống này: nó là nơi duy nhất trong toàn bộ dự án
biết cách "một chuỗi byte trở thành một object trên đĩa" và ngược lại.

Đây chính là ý tưởng cốt lõi trong
[ARCHITECTURE.md mục 1](../ARCHITECTURE.md#1-content-addressable-storage-blobs):
**content-addressable storage (CAS)** — địa chỉ lưu trữ của một object *là*
hash nội dung của chính nó, không phải một cái tên do người dùng đặt. Hệ quả:

- Hai file giống hệt nhau (dù khác tên) luôn hash ra cùng một SHA → tự động
  **dedupe**, chỉ lưu một bản.
- Nội dung có thể tự kiểm tra: hash lại object đọc được, so với tên file
  chứa nó — lệch nghĩa là hỏng dữ liệu.

Tất cả các module sau (`tree.py`, `commit.py`) đều gọi vào `objects.py` để
ghi/đọc — chúng không tự làm việc với `zlib` hay SHA-1.

## 3. Giải thích chi tiết

### 3.1. Ba hàm và luồng dữ liệu

```
                  bytes thô          // bytes thô + đã biết type
        (nội dung file/tree/commit)
                     │
                     ▼
  ┌────────────────────────────────┐
  │            hash_object         │ // chỉ tính SHA, KHÔNG đụng tới đĩa
  │       data, obj_type -> sh     │
  └────────────────────────────────┘
                     │ sha dùng làm tên file khi ghi
                     ▼
  ┌────────────────────────────────┐
  │           write_object()       │ // ghi xuống .tinigit/objects/
  │   repo, data, obj_type -> sha  │
  └──────────────────┬─────────────┘
                     │ đĩa: .tinigit/objects/<sha[:2]>/<sha[2:]>
                     ▼ 
  ┌────────────────────────────────┐
  │           read_object()        │ // đọc ngược lại từ đĩa
  │  repo, sha -> (obj_type, data) │
  └────────────────────────────────┘
```

`hash_object` tách riêng khỏi `write_object` vì tính hash **không nhất
thiết cần ghi đĩa** — ví dụ real Git có `git hash-object` (không `-w`) chỉ
để xem trước SHA sẽ là gì. Tách hai việc này cũng làm cho `hash_object`
dễ test độc lập: đưa vào bytes, so sánh SHA trả về với `git hash-object`
thật, không cần dựng cả một repo.

### 3.2. Định dạng object — pseudo-code

```
encode(data, obj_type):
    header = f"{obj_type} {len(data)}\0"       # ví dụ: "blob 14\0"
    return header + data                       # KHÔNG nén — dùng để hash

sha = SHA1( encode(data, obj_type) )           # hash trên bản CHƯA nén

on_disk_bytes = zlib.compress( encode(data, obj_type) )
path = repo.gitdir_path("objects", sha[:2], sha[2:])
```

Ba điểm cần nhớ khi cài đặt:

- **Hash được tính trên header + data, không phải chỉ `data`.** Header
  chứa `obj_type` và độ dài — nếu bỏ qua, một blob và một tree tình cờ có
  cùng bytes sẽ đụng SHA (hash collision giả). Đây cũng là định dạng thật
  của Git nên có thể đối chiếu trực tiếp với `git hash-object`.
- **Hash tính trên bytes CHƯA nén, nhưng lưu bytes ĐÃ nén.** Nếu hash sau
  khi nén, cùng một nội dung có thể ra SHA khác nhau tuỳ mức nén — phá vỡ
  tính chất content-addressable.
- **Đường dẫn tách `sha[:2]/sha[2:]`** — chỉ để tránh một thư mục chứa hàng
  triệu file phẳng; không ảnh hưởng gì tới cách tính SHA.

Xem định dạng byte chính xác tại [SPEC.md mục 2](../SPEC.md#2-object-format-blob--tree--commit).

### 3.3. Bảng chữ ký hàm

| Hàm | Tham số | Trả về | Đụng tới đĩa? |
|---|---|---|---|
| `hash_object` | `data: bytes`, `obj_type` | `sha: str` (40 hex) | Không |
| `write_object` | `repo`, `data: bytes`, `obj_type` | `sha: str` | Có — ghi (nếu SHA đó chưa tồn tại) |
| `read_object` | `repo`, `sha: str` | `(obj_type, data: bytes)` | Có — đọc |

`obj_type` dùng kiểu `Literal["blob", "tree", "commit"]` thay vì `str` tự
do — để type checker (và người đọc) biết ngay đây không phải một chuỗi bất
kỳ, mà chỉ có đúng ba giá trị hợp lệ theo [SPEC.md](../SPEC.md#2-object-format-blob--tree--commit).

### 3.4. CLI: `hash-object` và `cat-file -p`

Hai lệnh này (đã nối dây trong `cli.py`, xem [SPEC.md §6](../SPEC.md#6-cli-commands))
chỉ là lớp mỏng gọi vào ba hàm trên:

```
tinigit hash-object <file>:
    repo = Repository.find(".")
    data = đọc <file> ở dạng nhị phân
    sha  = write_object(repo, data, "blob")
    in ra sha

tinigit cat-file -p <sha>:
    repo = Repository.find(".")
    (_, data) = read_object(repo, sha)
    in ra data (nguyên dạng bytes)
```

Vì `hash-object` luôn ghi (không có tuỳ chọn `-w` như git thật) nên
SPEC.md mô tả hành vi là "write file's content as a blob" — đơn giản hoá
có chủ đích cho một dự án học tập, không phải thiếu sót.

## 4. Các quyết định thiết kế đáng chú ý

- **Idempotent theo thiết kế:** gọi `write_object` nhiều lần với cùng
  `data` phải luôn ra cùng `sha` và không lỗi — vì SHA trùng nghĩa là nội
  dung trùng, không cần ghi lại (hoặc ghi đè cũng vô hại vì nội dung y hệt).
  Đây là hệ quả trực tiếp của content-addressable storage, không phải một
  cơ chế cache riêng cần cài thêm.
- **`objects.py` không biết gì về cấu trúc bên trong tree/commit.** Nó chỉ
  thấy `data: bytes` — việc `data` của một tree object có cấu trúc
  `<mode> <name>\0<20-byte sha>` là chuyện của [SPEC.md §3](../SPEC.md#3-tree-entry-format),
  do `tree.py` (Phase 3) lo. Ranh giới này giữ `objects.py` đơn giản và
  dùng lại được cho cả ba loại object.
- **Không có giải nén/xử lý delta hay packfile ở đây** — đó là loose object
  format, cố tình đơn giản. Nén/pack là Phase 13, nằm ngoài phạm vi module
  này.

## 5. Liên hệ với phần tiếp theo

- **Phase 3** (`tree.py`) sẽ gọi `write_object(repo, tree_data, "tree")` để
  lưu một snapshot thư mục, và `read_object` để đọc lại — `tree_data` được
  `tree.py` tự lắp ráp theo định dạng ở [SPEC.md §3](../SPEC.md#3-tree-entry-format).
- **Phase 4** (`commit.py`) sẽ gọi `write_object(repo, commit_text.encode(), "commit")`
  theo cùng khuôn mẫu.
- Từ Phase 3 trở đi, không module nào khác cần biết `zlib` hay cách tính
  SHA nữa — tất cả đi qua ba hàm của module này, giống cách mọi module đi
  qua `repo.gitdir_path()` thay vì tự nối đường dẫn.

## 6. Tham khảo

- Mã nguồn: `src/tinigit/objects.py` (skeleton — thân hàm để tự cài đặt)
- CLI: `src/tinigit/cli.py` (`hash-object`, `cat-file -p`)
- Mô hình tổng thể: [ARCHITECTURE.md mục 1](../ARCHITECTURE.md#1-content-addressable-storage-blobs)
- Đặc tả chi tiết: [SPEC.md mục 2](../SPEC.md#2-object-format-blob--tree--commit)
- Roadmap & trạng thái: [PLAN.md Phase 2](../PLAN.md#phase-2--hash-object--blob)
