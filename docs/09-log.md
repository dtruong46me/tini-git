# Chương 9 — Log: đi ngược chuỗi parent

> **Mục tiêu**: duyệt đồ thị commit từ HEAD lùi về gốc, in ra lịch sử — và
> viết đúng hàm duyệt mà ba chương sau đều dùng lại.
>
> **Thời lượng**: ~1.5 giờ
> **Bạn sẽ viết**: `src/tinigit/log.py`, lệnh `tinigit log`
> **Yêu cầu trước**: [Chương 8](08-checkout.md)

---

## 9.1. Câu hỏi mở đầu

`git log` nhìn thì tầm thường: in danh sách commit. Nhưng:

- Lịch sử là một **đồ thị**, không phải danh sách. Git quyết định thứ tự in
  bằng cách nào?
- Vì sao khi có merge, cùng một commit có thể đi tới bằng **hai đường** — và
  chuyện gì xảy ra nếu bạn quên chống trùng?
- `git log` trên repo có 100.000 commit vẫn hiện ra ngay lập tức. Nó có duyệt
  hết không?

---

## 9.2. Lịch sử là một DAG

```
        C1 ──▶ C2 ──▶ C3 ──▶ C5 ──▶ C6      ◀── master
                 │            ▲
                 └──▶ C4 ─────┘
                             (C5 là merge commit: hai parent)
```

Mỗi commit ghi SHA của cha nó, nên các cạnh **chỉ đi ngược về quá khứ**.
Không có chu trình (một commit không thể là tổ tiên của chính nó — SHA của nó
sẽ phải chứa chính nó). Đây là một **đồ thị có hướng không chu trình (DAG)**.

Hai hệ quả cho `log`:

**1. Một commit có thể tới được bằng nhiều đường.** Ở sơ đồ trên, từ C6 đi
xuống: C5 → C3 → C2 và C5 → C4 → C2. C2 xuất hiện hai lần. Nếu duyệt ngây thơ
thì C1 và C2 sẽ bị in lặp, và với lịch sử nhiều merge lồng nhau, số lần lặp
tăng theo cấp số nhân. **Phải có tập `visited`.** Đó là đáp án câu hỏi thứ
hai.

**2. Cần một tiêu chí sắp xếp.** DAG không có thứ tự tuyến tính tự nhiên.
Git mặc định sắp theo **thời gian commit giảm dần** (mới nhất trước), dùng
một hàng đợi ưu tiên. Đây là đáp án câu hỏi đầu tiên — và nó chỉ là **một
lựa chọn hiển thị**, không phải sự thật về đồ thị (`--topo-order` cho thứ tự
khác).

---

## 9.3. Thuật toán

Phiên bản đơn giản (đủ cho chương này) — duyệt theo chiều rộng, có chống
trùng:

```
walk_commits(repo, start_sha):
    nếu start_sha là None:  return              # unborn branch
    visited = set()
    queue   = [start_sha]

    trong khi queue không rỗng:
        sha = queue.pop(0)
        nếu sha trong visited:  continue
        visited.add(sha)

        c = read_commit(repo, sha)
        yield (sha, c)
        queue.extend(c["parents"])              # 0, 1, hoặc 2+ phần tử
```

Bốn điểm:

- **`c["parents"]` là list** — quyết định thiết kế từ
  [Chương 5](05-commit.md#54-thiết-kế-commitpy) được đền đáp ở đây. Merge
  commit chỉ là một commit có hai phần tử trong list; thuật toán không cần
  biết gì đặc biệt.
- **`visited` kiểm tra ở lúc lấy ra, không phải lúc thêm vào.** Một SHA có
  thể được thêm vào queue hai lần trước khi được xử lý lần nào.
- **`yield`, không phải `return list`.** Đây là chi tiết trả lời câu hỏi thứ
  ba ở mục 9.1: `git log | head -5` chỉ cần đọc 5 commit đầu. Generator cho
  phép dừng giữa chừng; trả về list thì luôn phải duyệt hết 100.000 commit
  rồi mới in dòng đầu tiên.
- **Xử lý `None`** ngay dòng đầu — repo mới `init` chưa commit lần nào.

### Sắp theo thời gian

Duyệt theo chiều rộng cho thứ tự "hợp lý" khi lịch sử tuyến tính, nhưng lệch
khi có merge. Muốn giống Git thật, thay queue bằng **hàng đợi ưu tiên** theo
timestamp giảm dần:

```python
import heapq

def walk_commits(repo, start_sha):
    if start_sha is None:
        return
    visited, heap = set(), []
    heapq.heappush(heap, (-_commit_time(repo, start_sha), start_sha))

    while heap:
        _, sha = heapq.heappop(heap)
        if sha in visited:
            continue
        visited.add(sha)

        c = commit.read_commit(repo, sha)
        yield sha, c
        for p in c["parents"]:
            heapq.heappush(heap, (-_commit_time(repo, p), p))
```

Dấu trừ vì `heapq` là min-heap còn ta muốn mới nhất trước. `_commit_time` cắt
số timestamp từ dòng `committer` — nhớ rằng nó là số nguyên trong chuỗi
`"Tên <email> 1700000000 +0700"`.

**Lưu ý — `walk_commits` là hàm dùng chung, không phải hàm của lệnh `log`.**
Ba chương sau đều gọi nó: [Chương 11](11-merge.md) tìm tổ tiên chung,
[Chương 12](12-remote.md) tìm object cần gửi đi,
[Chương 13](13-gc.md) tìm tập object còn sống. Đặt nó ở chỗ dùng lại được
(`log.py` hoặc `graph.py`), đừng nhét vào tầng CLI.

---

## 9.4. Định dạng in

Bám sát Git thật để so bằng mắt cho nhanh:

```
commit a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0
Author: Alice <alice@example.com>
Date:   Tue Nov 14 21:13:20 2023 +0700

    thông điệp commit, thụt vào 4 dấu cách

commit 9f8e7d6c...
```

Chi tiết: message thụt vào **4 dấu cách**, và có **một dòng trống** giữa các
commit. Timestamp Unix đổi sang chuỗi đọc được bằng
`time.strftime("%a %b %d %H:%M:%S %Y", time.localtime(ts))` rồi ghép phần
lệch múi giờ đã lưu trong commit.

---

## 9.5. Kiểm chứng

```bash
mkdir /tmp/log-lab && cd /tmp/log-lab && tinigit init
printf 'a\n' > a.txt && tinigit commit -m "first"
printf 'b\n' > a.txt && tinigit commit -m "second"
printf 'c\n' > a.txt && tinigit commit -m "third"

$ tinigit log
commit 3c3c3c...
Author: ...
Date:   ...

    third

commit 2b2b2b...
...
```

Đối chiếu cấu trúc với Git thật (SHA sẽ khác vì timestamp khác, nhưng **số
lượng và thứ tự** phải trùng):

```bash
$ tinigit log | grep -c ^commit
3
$ git log --oneline | wc -l
3
```

`tests/test_ch09_log.py`:

```python
from tinigit.repository import Repository
from tinigit import objects, commit, log

WHEN = "1700000000 +0700"
AUTHOR = "Alice <alice@example.com>"


def _chain(repo, n):
    """Tạo chuỗi n commit tuyến tính, trả về list SHA từ cũ tới mới."""
    t = objects.write_object(repo, b"", "tree")
    shas, parent = [], None
    for i in range(n):
        parent = commit.write_commit(repo, t, parent, AUTHOR, f"c{i}", when=WHEN)
        shas.append(parent)
    return shas


def test_walk_is_newest_first(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    shas = _chain(repo, 3)

    walked = [sha for sha, _ in log.walk_commits(repo, shas[-1])]
    assert walked == list(reversed(shas))


def test_unborn_branch_yields_nothing(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    assert list(log.walk_commits(repo, None)) == []


def test_merge_commit_visited_once(tmp_path):
    """C2 tới được bằng hai đường — chỉ được in một lần."""
    repo = Repository.init(str(tmp_path / "r"))
    t = objects.write_object(repo, b"", "tree")

    c1 = commit.write_commit(repo, t, None, AUTHOR, "c1", when=WHEN)
    c2 = commit.write_commit(repo, t, c1, AUTHOR, "c2", when=WHEN)
    c3 = commit.write_commit(repo, t, c1, AUTHOR, "c3", when=WHEN)
    merge = commit.write_commit(repo, t, [c2, c3], AUTHOR, "merge", when=WHEN)

    walked = [sha for sha, _ in log.walk_commits(repo, merge)]
    assert len(walked) == len(set(walked)) == 4


def test_walk_is_lazy(tmp_path):
    """Generator: lấy 2 commit đầu không được đọc hết 100 commit."""
    repo = Repository.init(str(tmp_path / "r"))
    shas = _chain(repo, 100)

    it = log.walk_commits(repo, shas[-1])
    first_two = [next(it), next(it)]
    assert len(first_two) == 2
```

Test cuối cùng cần `write_commit` nhận được **danh sách** parent cho merge
commit — hãy mở rộng chữ ký thành `parents: Union[str, list[str], None]` ngay
bây giờ, [Chương 11](11-merge.md) sẽ cần.

---

## 9.6. Đối chiếu Git thật

| Điểm | Git thật | tinigit |
|---|---|---|
| Thứ tự mặc định | Hàng đợi ưu tiên theo thời gian commit | Giống (nếu làm bài tập 9.2) |
| `--graph`, `--oneline` | Có | Bài tập 9.3, 9.4 |
| Phân trang | Tự gọi `less` | In thẳng |
| `log <path>` | Lọc commit chạm vào một đường dẫn | Cần diff — sau Chương 10 |
| Đồng hồ lệch | Commit có timestamp sai vẫn hiển thị "sai" | Giống — thứ tự là theo timestamp, không phải theo cấu trúc |

Dòng cuối đáng nhớ: nếu máy ai đó lệch giờ, commit của họ có thể nhảy lên đầu
`git log`. Thứ tự hiển thị dựa trên **dữ liệu người dùng khai**, không phải
sự thật cấu trúc. `--topo-order` mới là thứ tự tôn trọng đồ thị.

---

## Bài tập

**9.1 — `walk_commits`** phiên bản BFS + `visited`, dùng `yield`.

**9.2 — Sắp theo thời gian** bằng `heapq`.

**9.3 — `tinigit log`** với định dạng ở mục 9.4.

**9.4 — `--oneline`**: `a1b2c3d third` mỗi commit một dòng (7 ký tự đầu SHA +
dòng đầu của message).

**9.5 — `-n <số>`**: giới hạn số commit in ra. Nếu `walk_commits` viết đúng
bằng `yield`, bài này chỉ tốn một dòng — và đó chính là phần thưởng cho việc
dùng generator.

**9.6 — `is_ancestor(repo, a, b)`**: `a` có phải tổ tiên của `b` không? Dùng
lại `walk_commits`. Hàm này khoá lại bài tập 7.4 (`branch -d` an toàn) và là
nền cho [Chương 11](11-merge.md).

**9.7 (Hiểu đồ thị)** — Không chạy code: với đồ thị ở mục 9.2, liệt kê thứ tự
in của (a) BFS thuần, (b) DFS thuần, (c) sắp theo thời gian, giả sử timestamp
tăng dần theo số thứ tự Cn. Ba kết quả có giống nhau không?

**9.8 (Nâng cao — `--graph`)** — Vẽ cột `*`, `|`, `\`, `/` bên trái như
`git log --graph`. Bài này khó hơn vẻ ngoài rất nhiều: bạn phải theo dõi các
"làn" đang mở tại mỗi dòng. Làm được thì bạn hiểu đồ thị commit sâu hơn hầu
hết người dùng Git.

---

## Tóm tắt

- Lịch sử là **DAG**, không phải danh sách. Cạnh chỉ đi về quá khứ.
- Bắt buộc có tập **`visited`** — nếu không, lịch sử có merge sẽ in lặp theo
  cấp số nhân.
- Thứ tự mặc định là **theo thời gian commit giảm dần**, cài bằng hàng đợi ưu
  tiên. Đó là lựa chọn hiển thị, không phải sự thật cấu trúc.
- Dùng **`yield`**: cho phép `-n 5` và `| head` dừng sớm thay vì duyệt hết.
- `walk_commits` là **hàm dùng chung** cho merge, remote và gc — đừng chôn nó
  trong tầng CLI.
- `parents` là list ngay từ Chương 5, nên merge commit không cần code đặc
  biệt ở đây.

---

[← Chương 8: Checkout](08-checkout.md) | [Mục lục](MUC-LUC.md) | [Chương 10: Diff →](10-diff.md)
