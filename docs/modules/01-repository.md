# Module 01 — Repository (`src/tinigit/repository.py`)

## 1. Tổng quan

- **File:** `src/tinigit/repository.py`
- **Phase:** [Phase 1 — Filesystem, CLI & Repository](../PLAN.md#phase-1--filesystem-cli--repository) (Done)
- **Vai trò:** định nghĩa class `Repository` — đại diện cho một kho
  `tinigit` trên đĩa. Nó biết thư mục làm việc (worktree) nằm ở đâu, thư mục
  dữ liệu nội bộ (`.tinigit/`) nằm ở đâu, biết cách tạo mới một repo
  (`init`) và cách tìm một repo đã tồn tại từ một thư mục con bất kỳ
  (`find`).

## 2. Tại sao cần module này

Mọi lệnh CLI về sau (`hash-object`, `commit`, `branch`, `checkout`...) đều
cần biết "đang thao tác trên repo nào, và các file/thư mục nội bộ của nó nằm
ở đâu". Nếu không có một nơi tập trung hoá logic này, mỗi lệnh sẽ tự viết
lại cách tính đường dẫn `.tinigit/...`, dễ lệch nhau và khó bảo trì khi cấu
trúc thư mục nội bộ thay đổi.

`Repository` đóng vai trò một "handle" duy nhất được truyền qua các module
khác ([`objects.py`](02-objects.md), `tree.py`, `commit.py` ở các phase
sau) — chúng nhận `repo` làm tham số và chỉ cần gọi `repo.gitdir_path(...)`,
không cần biết chi tiết cấu trúc thư mục nội bộ.

`find()` tồn tại vì thực tế người dùng git luôn gõ lệnh từ bất kỳ thư mục
con nào trong project — không ai muốn phải `cd` về đúng thư mục gốc mới chạy
được lệnh. Đây cũng chính là hành vi của git thật.

## 3. Giải thích chi tiết

### 3.1. Sơ đồ trách nhiệm

```
                 ┌────────────────────────┐
CLI (cli.py) ───▶│      Repository        │
                 │  worktree, gitdir       │
                 │  gitdir_path(*parts)    │
                 └───────────┬─────────────┘
                             │ mọi module khác chỉ biết "repo"
                             │ chứ không biết cấu trúc .tinigit/
                 ┌───────────▼─────────────┐
                 │  objects / tree / commit│
                 │  gọi repo.gitdir_path() │
                 └──────────────────────────┘
```

`Repository` là ranh giới duy nhất giữa "logic Git" (hash, tree, commit) và
"logic filesystem" (đường dẫn nằm ở đâu). Mọi module ở các phase sau nhận
`repo` làm tham số đầu tiên và không tự tính đường dẫn `.tinigit/...`.

### 3.2. Thuộc tính và hàm

| Tên | Vai trò | Tại sao |
|---|---|---|
| `GITDIR_NAME` (class attribute) | Hằng số `".tinigit"` | Một định nghĩa duy nhất, dùng chung bởi `init()` và `find()` — không thể lệch nhau. |
| `worktree` (instance attribute) | Đường dẫn **tuyệt đối** tới thư mục làm việc | Chuẩn hoá bằng `abspath` một lần duy nhất lúc tạo object, để phần còn lại của chương trình không phải quan tâm cwd hiện tại là gì. |
| `gitdir` (instance attribute) | `worktree/.tinigit`, tính sẵn trong `__init__` | Là phép biến đổi thuần từ `worktree`, không đổi theo thời gian — tính một lần, dùng lại nhiều lần. |
| `gitdir_path(*parts)` | Nối `*parts` vào `gitdir` | Chokepoint duy nhất để truy cập bên trong `.tinigit/`; nhận nhiều đối số rời thay vì một chuỗi đã nối sẵn để `os.path.join` tự lo phân cách thư mục khác nhau giữa Windows/POSIX. |
| `Repository.init(path)` | Tạo mới một repo tại `path` | Xem sơ đồ 3.3. |
| `Repository.find(path)` | Tìm repo gần nhất, đi ngược lên từ `path` | Xem sơ đồ 3.4. |

### 3.3. `init(path)` — pseudo-code

```
init(path):
    repo = Repository(path)
    if repo.gitdir đã tồn tại:
        raise lỗi  # không âm thầm ghi đè, tránh mất dữ liệu do gõ nhầm lệnh
    tạo repo.gitdir_path("objects")
    tạo repo.gitdir_path("refs", "heads")
    ghi repo.gitdir_path("HEAD") = "ref: refs/heads/master\n"
    return repo
```

Ba điểm đáng chú ý:

- **Raise thay vì ghi đè** khi `.tinigit` đã tồn tại — an toàn hơn khi lỡ
  gõ `init` hai lần trên cùng một thư mục.
- **Tạo khung `objects/` và `refs/heads/` ngay từ Phase 1**, dù chưa có
  module nào dùng tới — cấu trúc thư mục là "hợp đồng" các phase sau phụ
  thuộc vào (xem sơ đồ toàn cảnh ở [ARCHITECTURE.md](../ARCHITECTURE.md)).
- **`HEAD` mặc định trỏ tới `refs/heads/master` dưới dạng symbolic ref**,
  dù file đó chưa tồn tại — đây là cơ chế "nhánh chưa có commit nào" (unborn
  branch) của git thật. Xem
  [ARCHITECTURE.md mục 4](../ARCHITECTURE.md#4-refs-and-head--named-pointers).

### 3.4. `find(path)` — pseudo-code

```
find(path):
    current = abspath(path)
    lặp:
        nếu (current + "/.tinigit") là một THƯ MỤC:
            return Repository(current)
        parent = thư mục cha của current
        nếu parent == current:      # đã tới gốc ổ đĩa/filesystem
            raise lỗi "không tìm thấy repo"
        current = parent
```

```
   src/lib/utils.py        (bắt đầu tìm từ đây)
        │  không thấy .tinigit ở src/lib/ → đi lên
        ▼
   src/                    │ không thấy → đi lên
        ▼
   my-project/              ← .tinigit/ nằm ở đây → tìm thấy, dừng lại
        ▼ (nếu không có ở đây)
   /  (gốc filesystem)      ← parent == current → raise
```

Ba điểm đáng chú ý:

- **Đi ngược lên (walk up)** thay vì chỉ kiểm tra đúng `path` truyền vào —
  mô phỏng đúng hành vi git thật: chạy lệnh từ bất kỳ thư mục con nào trong
  project đều phải hoạt động.
- **Kiểm tra "là thư mục" chứ không chỉ "tồn tại"** — để không nhận nhầm một
  *file* tên `.tinigit` (rác, tạo nhầm) là một repo hợp lệ.
- **Điều kiện dừng `parent == current`** — cách phát hiện "đã tới gốc
  filesystem" không phụ thuộc hệ điều hành (đúng trên cả `/` của POSIX lẫn
  `C:\` của Windows), thay vì đếm số lần lặp hay so khớp một hằng số gốc ổ
  đĩa cụ thể.
- **Raise lỗi thay vì trả `None`** khi không tìm thấy — hầu hết lệnh (trừ
  `init`) đều bắt buộc phải có repo hợp lệ, nên báo lỗi ngay tại đây thay vì
  để `None` lọt xuống các tầng code sau.

## 4. Các quyết định thiết kế đáng chú ý

- Toàn bộ đường dẫn nội bộ đều đi qua `gitdir_path()` — không có chỗ nào
  khác hardcode `.tinigit/objects` bằng cách nối chuỗi tay. Nguyên tắc này
  nên giữ nguyên ở các module sau (`objects.py`, `tree.py`...).
- `Repository` không biết gì về Git object (blob/tree/commit) — nó chỉ quản
  lý cấu trúc filesystem. Đây là ranh giới trách nhiệm rõ ràng:
  `repository.py` trả lời "repo nằm ở đâu"; [`objects.py`](02-objects.md)
  (Phase 2) trả lời "nội dung bên trong ra sao".
- Không validate tên nhánh, không giới hạn ký tự trong đường dẫn, v.v. — cố
  tình bỏ qua vì nằm ngoài phạm vi học tập của phase này (xem
  [PRD.md mục Non-goals](../PRD.md#non-goals)).

## 5. Liên hệ với phần tiếp theo

- **Phase 2** ([`objects.py`](02-objects.md)) gọi
  `repo.gitdir_path("objects", sha[:2], sha[2:])` để ghi/đọc blob — dựa hoàn
  toàn vào thư mục `objects/` đã được `init()` tạo sẵn ở phase này.
- **Phase 4** (`commit.py`) và **Phase 6** (branch) sẽ ghi đè nội dung file
  `refs/heads/master` (và các file khác trong `refs/heads/`) — thư mục này
  cũng đã được tạo khung sẵn từ `init()`.
- **Phase 5** (HEAD) sẽ đọc/ghi lại đúng file `.tinigit/HEAD` mà `init()`
  khởi tạo, chỉ thêm logic phân biệt "ref" và "sha" thay vì đọc trực tiếp
  bằng `open()` như hiện tại.
- `cli.py` hiện tại gọi trực tiếp `Repository.init()`. Các lệnh sau này
  (`status`, `commit`, `branch`...) sẽ gọi `Repository.find(".")` trước
  tiên để lấy `repo`, rồi mới gọi tiếp các hàm ở module tương ứng — đúng như
  `hash-object`/`cat-file` đã bắt đầu làm ở Phase 2.

## 6. Tham khảo

- Mã nguồn: `src/tinigit/repository.py`
- Mô hình tổng thể: [ARCHITECTURE.md mục 4](../ARCHITECTURE.md#4-refs-and-head--named-pointers) (refs và HEAD)
- Đặc tả chi tiết: [SPEC.md mục 1](../SPEC.md#1-repository-layout) (Repository layout)
- Roadmap & trạng thái: [PLAN.md Phase 1](../PLAN.md#phase-1--filesystem-cli--repository)
