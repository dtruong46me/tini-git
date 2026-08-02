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
khác (`objects.py`, `tree.py`, `commit.py` ở các phase sau) — chúng nhận
`repo` làm tham số và chỉ cần gọi `repo.gitdir_path(...)`, không cần biết
chi tiết cấu trúc thư mục nội bộ. Đây đúng là ranh giới trách nhiệm mà
[PLAN.md Phase 2](../PLAN.md#phase-2--hash-object--blob) giả định sẵn: các
module xử lý object nhận `repo` và không biết gì khác về nội bộ
`Repository`.

`find()` tồn tại vì thực tế người dùng git luôn gõ lệnh từ bất kỳ thư mục
con nào trong project — không ai muốn phải `cd` về đúng thư mục gốc mới chạy
được lệnh. Đây cũng chính là hành vi của git thật.

## 3. Giải thích chi tiết

### 3.1. Hằng số `GITDIR_NAME = ".tinigit"`

Đặt thành hằng số ở cấp class thay vì để chuỗi `".tinigit"` rải rác trong
code, vì hai lý do: dễ đổi tên thư mục nội bộ về sau nếu cần (ví dụ khi cần
cô lập môi trường test), và đảm bảo `init()` và `find()` luôn dùng chung
đúng một định nghĩa — không thể lệch nhau.

### 3.2. `__init__(self, worktree)`

```python
self.worktree = os.path.abspath(worktree)
self.gitdir = os.path.join(self.worktree, self.GITDIR_NAME)
```

**Tại sao dùng `os.path.abspath` thay vì giữ nguyên đường dẫn tương đối?**
Vì thư mục làm việc hiện tại (cwd) của tiến trình có thể là bất kỳ đâu tại
thời điểm gọi lệnh, và một đường dẫn tương đối chỉ có ý nghĩa gắn liền với
cwd tại đúng thời điểm đó. Nếu lưu nguyên dạng tương đối, `repo.worktree` sẽ
trở nên sai lệch nếu sau đó có đoạn code khác đổi cwd, hoặc nếu object
`Repository` được truyền qua nhiều lớp hàm gọi nhau. Chuẩn hoá về đường dẫn
tuyệt đối một lần duy nhất, ngay tại nơi tạo object, giúp toàn bộ phần còn
lại của chương trình không cần quan tâm tới cwd nữa.

**Tại sao tính sẵn `gitdir` trong `__init__` thay vì tính lại mỗi khi cần?**
Vì `gitdir` là một phép biến đổi thuần từ `worktree` (`worktree + ".tinigit"`)
— không có trạng thái runtime nào làm nó thay đổi sau khi object đã được
tạo. Tính một lần, lưu lại, để tránh lặp lại `os.path.join` ở khắp nơi trong
codebase.

### 3.3. `gitdir_path(self, *parts)`

```python
return os.path.join(self.gitdir, *parts)
```

**Tại sao cần hàm này thay vì để mỗi nơi tự viết**
`os.path.join(repo.gitdir, "objects", sha[:2], sha[2:])`?
Đây là điểm thắt cổ chai (chokepoint) duy nhất cho mọi truy cập vào bên
trong `.tinigit/`. Toàn bộ cấu trúc thư mục nội bộ (`objects/`,
`refs/heads/`, `HEAD`) chỉ "được biết" thông qua hàm này. Lợi ích: nếu sau
này cấu trúc thư mục nội bộ thay đổi (ví dụ thêm `refs/tags/`), không có chỗ
nào khác trong codebase phải sửa theo — mọi lời gọi `gitdir_path(...)` vẫn
tự động đúng.

**Tại sao nhận `*parts` (số lượng đối số bất kỳ) thay vì một chuỗi path đã
nối sẵn?** Để không phải quan tâm tới dấu phân cách thư mục khác nhau giữa
Windows (`\`) và POSIX (`/`) — `os.path.join` tự xử lý việc đó, gọi hàm bằng
các thành phần rời (`"objects", sha[:2], sha[2:]`) portable hơn tự nối chuỗi
bằng tay.

### 3.4. `Repository.init(path)` (classmethod)

```python
repo = cls(path)
if os.path.exists(repo.gitdir):
    raise Exception(f"Repository already exists at {repo.gitdir}")

os.makedirs(repo.gitdir_path("objects"))
os.makedirs(repo.gitdir_path("refs", "heads"))

with open(repo.gitdir_path("HEAD"), "w") as f:
    f.write("ref: refs/heads/master\n")

return repo
```

**Tại sao kiểm tra `os.path.exists(repo.gitdir)` rồi raise, thay vì ghi
đè?** Vì gọi `init` lần hai trên một repo đã tồn tại rất dễ xảy ra do gõ
nhầm lệnh, và ghi đè âm thầm có thể xoá mất dữ liệu (objects, refs) của repo
cũ. Ở đây, hành vi là raise lỗi rõ ràng ngay lập tức — an toàn và dễ nhận
biết hơn khi gõ nhầm, đặc biệt phù hợp với một dự án học tập.

**Tại sao tạo sẵn `objects/` và `refs/heads/` ngay từ `init`, dù các module
tương ứng (`objects.py`) chưa tồn tại?** Vì cấu trúc thư mục là "hợp đồng"
mà các phase sau phụ thuộc vào — `objects.py` (Phase 2) giả định `objects/`
đã tồn tại sẵn; `commit.py`/`branch` (Phase 4, 6) giả định `refs/heads/` đã
tồn tại sẵn. Tạo khung đầy đủ ngay từ Phase 1 nghĩa là phase này định nghĩa
xong toàn bộ "bộ khung" của repo trước; các phase sau chỉ việc đổ nội dung
vào khung đó — đúng tinh thần roadmap "mỗi phase thêm đúng một khái niệm"
của PLAN.md.

**Tại sao nội dung mặc định của `HEAD` là `"ref: refs/heads/master\n"`, chứ
không phải để trống hay ghi thẳng một SHA?** Vì một repo vừa khởi tạo chưa
có commit nào, nên chưa có SHA nào để trỏ tới. Nhưng repo vẫn cần biết
"nhánh hiện tại là gì" để lần commit đầu tiên biết phải ghi kết quả vào ref
nào — do đó HEAD trỏ tới `refs/heads/master` dưới dạng **symbolic ref**
(định dạng `ref: <path>`), dù file `refs/heads/master` chưa hề được tạo ra.
Đây chính là cơ chế "nhánh chưa có commit nào" (unborn branch) của git thật.
Xem thêm [ARCHITECTURE.md mục 4](../ARCHITECTURE.md#4-refs-and-head--named-pointers)
để hiểu bản chất symbolic ref so với raw SHA.

**Tại sao trả về object `repo` thay vì `None` hay chỉ một đường dẫn?** Để
nơi gọi (`cli.py`, hoặc script scratch test) có thể dùng ngay object đó để
làm việc tiếp — ví dụ in ra `repo.gitdir` — mà không cần gọi lại
`Repository.find()` ngay sau khi vừa `init` xong.

### 3.5. `Repository.find(path)` (classmethod)

```python
current_path = os.path.abspath(path)

while True:
    candidate = os.path.join(current_path, cls.GITDIR_NAME)
    if os.path.isdir(candidate):
        return cls(current_path)

    parent = os.path.dirname(current_path)
    if parent == current_path:
        raise Exception(f"No repository found in {path} or its parent directories.")

    current_path = parent
```

**Tại sao phải "đi ngược lên" (walk up) thay vì chỉ kiểm tra đúng `path`
được truyền vào?** Vì người dùng thực tế gõ lệnh từ bất kỳ thư mục con nào
trong project (`src/lib/`, `tests/`...), không phải lúc nào cũng đứng ở thư
mục gốc. Nếu `find()` chỉ kiểm tra đúng `path` được truyền vào, mọi lệnh sẽ
chỉ chạy được khi đứng đúng ở gốc repo — bất tiện và không giống hành vi git
thật.

**Tại sao dùng `os.path.isdir(candidate)` chứ không phải
`os.path.exists(candidate)`?** Để phân biệt trường hợp `.tinigit` là một
thư mục (repo hợp lệ) với trường hợp `.tinigit` chỉ là một *file* trùng tên
do vô tình tạo ra. `os.path.exists` trả `True` cho cả hai trường hợp, khiến
`find()` có thể nhận nhầm một file rác là repo hợp lệ rồi khởi tạo
`Repository` với `gitdir` trỏ vào một file, gây lỗi khó hiểu ở các bước sau.
Dùng `isdir` giúp vòng lặp tự động bỏ qua file rác đó và tiếp tục đi lên tìm
thư mục cha. Hành vi này **đã đúng ngay từ bây giờ** — mục cleanup trong
[PLAN.md Phase 1](../PLAN.md#phase-1--filesystem-cli--repository) chỉ yêu
cầu *viết test* để xác nhận điều này, code không cần sửa thêm gì.

**Tại sao điều kiện dừng vòng lặp là `parent == current_path`, thay vì đếm
số lần lặp hay so sánh với một hằng số gốc ổ đĩa?** Đây là cách phát hiện
"đã tới thư mục gốc của hệ thống file" mà không phụ thuộc hệ điều hành: trên
POSIX, `os.path.dirname("/")` trả về `"/"` — chính nó; trên Windows,
`os.path.dirname("C:\\")` cũng trả về `"C:\\"` — chính nó. Nghĩa là khi đã
lên tới gốc, "thư mục cha" và "thư mục hiện tại" là cùng một đường dẫn,
không thể đi lên thêm được nữa. So sánh chuỗi theo cách này chạy đúng trên
cả hai hệ điều hành mà không cần biết trước ký tự phân tách hay tên ổ đĩa.

**Tại sao `find()` raise `Exception` chung chung thay vì trả về `None`?**
Vì hầu như mọi lệnh (trừ `init`) đều bắt buộc phải có một repo hợp lệ mới
chạy được — không tồn tại một "trường hợp hợp lệ" nào mà thiếu repo cả. Bắt
lỗi ngay tại `find()` bằng exception giúp lỗi lộ ra sớm và rõ ràng (fail
fast), thay vì để `None` len lỏi xuống các tầng code sau và gây lỗi khó hiểu
ở một chỗ khác (ví dụ `AttributeError: NoneType object has no attribute
'gitdir'`).

## 4. Các quyết định thiết kế đáng chú ý

- Toàn bộ đường dẫn nội bộ đều đi qua `gitdir_path()` — không có chỗ nào
  trong `repository.py` hardcode `.tinigit/objects` bằng cách nối chuỗi tay,
  ngoại trừ đúng một chỗ: định nghĩa `GITDIR_NAME`. Nên giữ nguyên nguyên
  tắc này khi viết các module sau (`objects.py`, `tree.py`...).
- `Repository` không biết gì về Git object (blob/tree/commit) — nó chỉ quản
  lý cấu trúc filesystem. Đây là ranh giới trách nhiệm rõ ràng:
  `repository.py` trả lời "repo nằm ở đâu"; `objects.py` (Phase 2) sẽ trả
  lời "nội dung bên trong ra sao". Tách hai mối quan tâm này ngay từ đầu
  giúp việc thêm module mới không phải sửa lại `repository.py`.
- Không validate tên nhánh, không giới hạn ký tự trong đường dẫn, v.v. — cố
  tình bỏ qua vì nằm ngoài phạm vi học tập của phase này (xem
  [PRD.md mục Non-goals](../PRD.md#non-goals)).

## 5. Liên hệ với phần tiếp theo

- **Phase 2** (`objects.py`) sẽ gọi
  `repo.gitdir_path("objects", sha[:2], sha[2:])` để ghi/đọc blob — dựa hoàn
  toàn vào thư mục `objects/` đã được `init()` tạo sẵn ở phase này.
- **Phase 4** (`commit.py`) và **Phase 6** (branch) sẽ ghi đè nội dung file
  `refs/heads/master` (và các file khác trong `refs/heads/`) — thư mục này
  cũng đã được tạo khung sẵn từ `init()`.
- **Phase 5** (HEAD) sẽ đọc/ghi lại đúng file `.tinigit/HEAD` mà `init()`
  khởi tạo, chỉ thêm logic phân biệt "ref" và "sha"
  (`head.read_head` / `head.write_head`) thay vì đọc trực tiếp bằng `open()`
  như hiện tại.
- `cli.py` hiện tại gọi trực tiếp `Repository.init()`. Các lệnh sau này
  (`status`, `commit`, `branch`...) sẽ gọi `Repository.find(".")` trước
  tiên để lấy `repo`, rồi mới gọi tiếp các hàm ở module tương ứng.

## 6. Tham khảo

- Mã nguồn: `src/tinigit/repository.py`
- Mô hình tổng thể: [ARCHITECTURE.md mục 4](../ARCHITECTURE.md#4-refs-and-head--named-pointers) (refs và HEAD)
- Đặc tả chi tiết: [SPEC.md mục 1](../SPEC.md#1-repository-layout) (Repository layout)
- Roadmap & trạng thái: [PLAN.md Phase 1](../PLAN.md#phase-1--filesystem-cli--repository)
