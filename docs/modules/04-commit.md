# Module 04 — Commit (`src/tinigit/commit.py`)

## 1. Tổng quan

- **File:** `src/tinigit/commit.py`
- **Phase:** [Phase 4 — Commit](../PLAN.md#phase-4--commit)
- **Vai trò:** gắn một tree snapshot (Phase 3) vào **lịch sử** — ai tạo ra
  nó, khi nào, commit nào đứng trước nó, và thông điệp gì đi kèm. Đây là
  object cuối cùng trong ba loại object (`blob`, `tree`, `commit`); từ đây
  trở đi mọi thứ mới có khái niệm "thời gian" và "chuỗi các thay đổi".

## 2. Tại sao cần module này

[`tree.py`](03-tree.md) (Phase 3) cho một SHA duy nhất mô tả toàn bộ working
directory tại một thời điểm — nhưng một SHA tree đứng một mình thì không có
lịch sử: không biết nó được tạo sau tree nào, ai tạo, lúc nào. Nếu dừng lại
ở tree, `tinigit` chỉ là một công cụ chụp ảnh thư mục, không phải một hệ
quản lý phiên bản.

`commit.py` giải quyết đúng vấn đề đó, đúng như
[ARCHITECTURE.md mục 3](../ARCHITECTURE.md#3-commit--a-snapshot-with-history)
mô tả: một commit là một tree cộng với siêu dữ liệu và một con trỏ `parent`
trỏ về commit trước nó. Vì mỗi commit tự mang SHA của commit cha, nối các
commit lại theo `parent` tạo thành một **chuỗi** (sau này là **DAG** khi có
merge, Phase 10) — chính chuỗi này là thứ `tinigit log` (Phase 8) sẽ đi
ngược, và là thứ mỗi branch ref (Phase 6) sẽ trỏ vào đầu.

Cũng như tree, một commit vẫn chỉ là "dữ liệu" được băm và lưu qua
`objects.write_object` — không có cơ chế lưu trữ riêng, chỉ có một cách
**mã hoá text** riêng cho `data`.

## 3. Giải thích chi tiết

### 3.1. Một commit là gì, ở dạng bytes

```
data của một commit object = text UTF-8, dạng "header + blank line + message":

    tree <40 ký tự hex>
    parent <40 ký tự hex>        <- CHỈ xuất hiện nếu có commit cha
    author <name> <email> <unix-timestamp> <tz-offset>
    committer <name> <email> <unix-timestamp> <tz-offset>
                                  <- đúng một dòng trống
    <message, có thể nhiều dòng>
```

Khác với tree (§3.1 của [03-tree.md](03-tree.md)) — nơi SHA con được lưu
dưới dạng **20 byte nhị phân** — SHA trong commit (`tree <sha>`,
`parent <sha>`) là **40 ký tự hex dạng text**, giống mọi SHA khác trong dự
án (refs, HEAD, CLI output). Đây là object type duy nhất mà `data` của nó
là text thuần, không có byte nhị phân xen vào — nên `write_commit` chỉ cần
ráp chuỗi rồi `.encode()`, không cần `bytes.fromhex()` như `tree.py`.

Xem định dạng chính xác tại [SPEC.md §4](../SPEC.md#4-commit-format).

### 3.2. `write_commit` — ráp text rồi giao cho `objects.py`

```
write_commit(repo, tree_sha, parent_sha, author, message):

    dòng 1:              "tree <tree_sha>"
    dòng 2 (nếu có cha):  "parent <parent_sha>"     // bỏ hẳn dòng này nếu parent_sha là None
    dòng kế:              "author <author>"
    dòng kế:              "committer <author>"      // dùng LẠI cùng chuỗi author
    dòng kế:              ""                        // dòng trống bắt buộc
    dòng cuối:            message (đã rstrip) + "\n"

    data = nối tất cả dòng trên, encode UTF-8
    return write_object(repo, data, "commit")        // tái dùng nguyên xi Phase 2
```

`author` ở đây không phải một object có cấu trúc — nó là một **chuỗi đã
định dạng sẵn** `"<name> <email> <unix-timestamp> <tz-offset>"`, do CLI lắp
ráp trước khi gọi vào (§3.4). `write_commit` không tự đi lấy giờ hệ thống
hay danh tính người dùng — nó chỉ biết cách xếp một chuỗi `author` đã có
sẵn vào đúng vị trí trong text. Điều này giữ `commit.py` thuần về **định
dạng**, tách khỏi việc "danh tính tác giả lấy từ đâu" (biến môi trường, giờ
hệ thống) — việc đó là của tầng gọi nó.

### 3.3. `read_commit` — parse ngược lại

```
read_commit(repo, sha):
    (_, data) = read_object(repo, sha)         // tái dùng nguyên xi Phase 2
    text = data đã decode UTF-8

    tách text tại DÒNG TRỐNG ĐẦU TIÊN ("\n\n")
        -> phần trước = header_text (nhiều dòng "key value")
        -> phần sau   = message

    result = {"parents": []}
    với mỗi dòng trong header_text:
        key, value = tách dòng tại dấu cách đầu tiên
        NẾU key == "parent":  result["parents"].append(value)   // có thể lặp lại (merge, Phase 10)
        NGƯỢC LẠI:            result[key] = value                // "tree", "author", "committer"

    result["message"] = message
    return result
```

Vì `parent` có thể lặp lại nhiều dòng (merge commit ở Phase 10) trong khi
`tree`/`author`/`committer` chỉ xuất hiện đúng một lần, hai loại key được
gom khác nhau: `parents` luôn là một `list` (có thể rỗng), các key còn lại
là giá trị đơn — đây là lý do trả về `dict` thay vì một tuple cố định như
`read_tree`.

### 3.4. Bảng chữ ký hàm

| Hàm | Tham số | Trả về |
|---|---|---|
| `write_commit` | `repo`, `tree_sha: str`, `parent_sha: str \| None`, `author: str`, `message: str` | `sha: str` (40 hex) |
| `read_commit` | `repo`, `sha: str` | `dict` — khoá `tree`, `parents` (list), `author`, `committer`, `message` |

### 3.5. CLI: `tinigit commit -m "message"`

Đây là lệnh đầu tiên phải phối hợp **ba khái niệm cùng lúc**: tree (Phase
3), commit (module này), và ref/HEAD (chính thức hoá ở Phase 5, nhưng cần
đọc/ghi ngay từ đây vì `PLAN.md` yêu cầu `commit` phải "update the current
branch ref"). Vì `head.py` chưa tồn tại, phần đọc/ghi `HEAD` và ref nhánh
hiện nằm trực tiếp trong `cli.py`, ở mức tối thiểu cần để `commit` chạy
được:

```
tinigit commit -m <message>:
    repo     = Repository.find(".")
    tree_sha = write_tree(repo, repo.worktree)              // Phase 3

    head = đọc nội dung file .tinigit/HEAD

    NẾU head bắt đầu bằng "ref: ":
        ref_path = đường dẫn refs/heads/<branch> tương ứng
    NGƯỢC LẠI (detached HEAD):
        ref_path = None    // HEAD tự nó chứa sha, không qua ref nào

    NẾU ref_path là None:               parent_sha = head (chính sha đó)
    NGƯỢC LẠI NẾU ref_path đã tồn tại:  parent_sha = đọc sha trong file đó
    NGƯỢC LẠI:                          parent_sha = None   // commit đầu tiên trên nhánh

    author = "<tên> <email> <timestamp hiện tại> <múi giờ hiện tại>"
             // tên/email lấy từ biến môi trường GIT_AUTHOR_NAME / GIT_AUTHOR_EMAIL,
             // mặc định "tinigit <tinigit@example.com>" nếu không đặt

    commit_sha = write_commit(repo, tree_sha, parent_sha, author, message)

    // cập nhật con trỏ: ghi commit_sha vào ref nhánh hiện tại
    // (hoặc thẳng vào HEAD nếu đang detached)
    ghi commit_sha vào (ref_path nếu có, ngược lại HEAD)

    in ra commit_sha
```

Ba nhánh của khối `NẾU/NGƯỢC LẠI` tính `parent_sha` chính là điểm khác biệt
duy nhất giữa "commit đầu tiên của một repo" và "mọi commit sau đó": không
có xử lý đặc biệt nào khác — `write_commit` chỉ đơn giản không nhận được
`parent_sha` (là `None`) ở lần đầu, và bỏ hẳn dòng `parent` (§3.2).

## 4. Các quyết định thiết kế đáng chú ý

- **`author` là một chuỗi đã định dạng sẵn, không phải object có cấu trúc.**
  `commit.py` không biết `name`/`email`/`timestamp` tách rời nhau — nó chỉ
  ráp một chuỗi có sẵn vào đúng chỗ. Giữ `write_commit` thuần về định dạng
  text, đẩy việc "identity lấy từ đâu" ra ngoài, giống cách `tree.py`
  (Phase 3) không tự quyết định file nào bị bỏ qua ngoài `.tinigit/`.
- **`committer` luôn dùng lại đúng chuỗi `author`.** Dự án không có hệ
  thống config kiểu `git config user.name`, cũng không có khái niệm "người
  áp dụng commit khác người viết commit" (cherry-pick, rebase — đều nằm
  ngoài phạm vi theo [PRD.md § Non-goals](../PRD.md#non-goals)). Tách hai
  giá trị này ra chỉ thêm tham số mà không phục vụ mục tiêu học tập nào.
- **Không có `head.py` chính thức ở Phase này.** Việc đọc `HEAD`/ghi ref
  nhánh hiện nằm tạm trong `cli.py`, ở mức tối thiểu để `commit` hoạt động
  đúng — Phase 5 sẽ rút phần này ra thành `head.read_head`/`head.write_head`
  có cấu trúc rõ ràng hơn (`("ref", ...)` / `("sha", ...)`), lúc đó
  `cli.py` sẽ gọi vào đó thay vì tự parse text.
- **Message được `rstrip()` trước khi ghi, rồi luôn thêm đúng một `\n`.**
  Khớp hành vi thật của `git commit -m`: nội dung message trên đĩa luôn kết
  thúc bằng đúng một dòng mới, bất kể người dùng gõ thêm khoảng trắng/dòng
  trống ở cuối hay không — xác nhận bằng cách so `git cat-file -p` thật ở
  dạng hex dump.
- **Không hỗ trợ `GIT_AUTHOR_DATE`/`GIT_COMMITTER_DATE`.** Timestamp luôn
  lấy giờ hệ thống tại thời điểm chạy — việc cho phép giả lập ngày giờ
  (thường chỉ dùng để test hoặc rebase) nằm ngoài phạm vi học tập của
  phase này.

## 5. Liên hệ với phần tiếp theo

- **Phase 5** (`head.py`) sẽ tách phần đọc/ghi `HEAD` hiện đang nằm trong
  `cli.py` (§3.5) ra thành `read_head`/`write_head` có cấu trúc rõ ràng,
  dùng lại cho cả `commit`, `checkout`, và `status`.
- **Phase 6** (`branch.py`) tạo/xoá đúng những file mà `commit` đang ghi
  vào (`refs/heads/<name>`) — `commit` là nơi đầu tiên những file này có
  nội dung.
- **Phase 7** (`checkout`) sẽ đọc ngược `read_commit(sha)["tree"]` rồi gọi
  `read_tree` (Phase 3) đệ quy để phục hồi working directory.
- **Phase 8** (`log`) đi theo đúng chuỗi `read_commit(sha)["parents"]` lùi
  từ `HEAD` — đây là lý do `parents` luôn là `list`, kể cả khi chỉ có một
  phần tử: Phase 10 (merge) sẽ cần commit có nhiều hơn một `parent`.

## 6. Tham khảo

- Mã nguồn: `src/tinigit/commit.py`
- CLI: `src/tinigit/cli.py` (`commit -m`)
- Mô hình tổng thể: [ARCHITECTURE.md mục 3](../ARCHITECTURE.md#3-commit--a-snapshot-with-history)
- Đặc tả chi tiết: [SPEC.md mục 4](../SPEC.md#4-commit-format)
- Roadmap & trạng thái: [PLAN.md Phase 4](../PLAN.md#phase-4--commit)
