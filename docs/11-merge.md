# Chương 11 — Merge: tổ tiên chung và hợp nhất ba chiều

> **Mục tiêu**: tìm merge base, hợp nhất hai nhánh đã rẽ, sinh conflict marker
> khi cần, và viết commit có **hai** parent. Đây là chương khép lại phần lõi
> của khoá học.
>
> **Thời lượng**: ~4 giờ
> **Bạn sẽ viết**: `src/tinigit/merge.py`, lệnh `tinigit merge`
> **Yêu cầu trước**: [Chương 10](10-diff.md)

---

## 11.1. Câu hỏi mở đầu

- Vì sao merge cần **ba** phiên bản của mỗi file chứ không phải hai?
- "Fast-forward" là gì, và vì sao nó **không** tạo commit mới?
- Vì sao Git đôi khi tự merge được hai thay đổi trong cùng một file, đôi khi
  lại báo xung đột?
- `<<<<<<<` `=======` `>>>>>>>` thực chất là cái gì?

---

## 11.2. Vì sao cần ba chiều

Giả sử `a.txt` ở hai nhánh khác nhau:

```
ours:   "xin chao"
theirs: "hello"
```

Chỉ nhìn hai bản này, **không thể** biết ai đã đổi. Có thể ours đổi, có thể
theirs đổi, có thể cả hai. Thiếu thông tin.

Thêm bản gốc — tức nội dung tại **tổ tiên chung** — thì mọi thứ sáng tỏ ngay:

| base | ours | theirs | Kết luận | Kết quả |
|---|---|---|---|---|
| `A` | `A` | `A` | Không ai đổi | `A` |
| `A` | `B` | `A` | Chỉ ours đổi | `B` |
| `A` | `A` | `B` | Chỉ theirs đổi | `B` |
| `A` | `B` | `B` | Hai bên đổi **giống nhau** | `B` |
| `A` | `B` | `C` | Hai bên đổi **khác nhau** | **XUNG ĐỘT** |

Năm dòng này *là* toàn bộ thuật toán merge. Đó là đáp án câu hỏi đầu tiên:
chiều thứ ba (base) là thứ biến "hai chuỗi khác nhau" thành "ai đã làm gì".

---

## 11.3. Merge base: tổ tiên chung gần nhất

```
        C1 ──▶ C2 ──▶ C3 ──▶ C4        ◀── master  (ours)
                 │
                 └──▶ C5 ──▶ C6        ◀── feature (theirs)

        merge base = C2
```

Merge base là commit **gần nhất** mà cả hai nhánh đều với tới được. Thuật
toán đủ dùng cho khoá học:

```
merge_base(repo, sha_a, sha_b):
    ancestors_a = { sha cho mỗi (sha, _) trong walk_commits(repo, sha_a) }

    cho mỗi (sha, _) trong walk_commits(repo, sha_b):   # đã sắp mới → cũ
        nếu sha trong ancestors_a:
            return sha              # commit đầu tiên khớp = gần nhất
    return None                     # hai lịch sử không liên quan
```

`walk_commits` từ [Chương 9](09-log.md#93-thuật-toán) được dùng lại nguyên
vẹn — đúng như đã hẹn.

**Lưu ý — đây là phiên bản đơn giản hoá.** Với lịch sử nhiều merge lồng nhau,
có thể tồn tại **nhiều** merge base ngang hàng. Git thật xử lý bằng chiến
lược `recursive`: merge các base lại với nhau thành một base ảo, rồi mới merge
tiếp. Ngoài phạm vi khoá học (bài tập 11.7). Với lịch sử tuyến tính rẽ nhánh
bình thường, thuật toán trên cho đúng kết quả.

### Hai trường hợp đặc biệt phải bắt trước

```
merge_base == theirs   →  ĐÃ MERGE RỒI. Không làm gì. "Already up to date."
merge_base == ours     →  FAST-FORWARD. Chỉ dời ref, KHÔNG tạo commit.
```

Fast-forward là đáp án câu hỏi thứ hai:

```
    trước:  C1 ──▶ C2 ──▶ C3          ours = C1... khoan, ours = C1
                    ▲
                   ours (master)      theirs (feature) = C3

    Vì ours là tổ tiên của theirs, "hợp nhất" chỉ là DỜI NHÃN:

    sau:    C1 ──▶ C2 ──▶ C3
                            ▲
                          master
```

Không có gì để hoà giải — mọi thay đổi của theirs đã bao gồm ours. Tạo một
merge commit ở đây chỉ thêm nhiễu vào lịch sử, nên Git dời ref và xong. (Cờ
`--no-ff` bắt tạo commit, để giữ dấu vết rằng đã từng có nhánh.)

---

## 11.4. Merge ba chiều, hai tầng

Giống [Chương 10](10-diff.md), merge cũng có hai tầng.

### Tầng 1 — mức file

Với mỗi đường dẫn xuất hiện trong bất kỳ tree nào của base/ours/theirs:

```
       base    ours    theirs    →  kết quả
       ────────────────────────────────────────────────
       có      giống   giống     →  giữ nguyên
       có      đổi     giống     →  lấy ours
       có      giống   đổi       →  lấy theirs
       có      đổi     đổi (khác)→  merge nội dung (tầng 2)
       không   có      không     →  lấy ours (file mới của ours)
       không   không   có        →  lấy theirs (file mới của theirs)
       không   có      có (khác) →  XUNG ĐỘT "cả hai cùng thêm"
       có      xoá     đổi       →  XUNG ĐỘT "modify/delete"
```

So sánh bằng **SHA**, không phải nội dung — nhanh hơn nhiều, và ở tầng này
chỉ cần biết "có khác không".

### Tầng 2 — mức dòng, và conflict marker

Khi cả hai cùng sửa một file, ta so từng **khối dòng**. Nếu ours và theirs
sửa các khối **không giao nhau**, ghép cả hai lại — đây là đáp án câu hỏi thứ
ba ở mục 11.1: Git tự merge được khi hai người sửa **hai chỗ khác nhau** của
cùng một file. Chỉ khi hai bên đụng vào **cùng một khối dòng** mới là xung
đột.

Cài đặt gọn nhất bằng thư viện chuẩn: `difflib.SequenceMatcher` giữa
base↔ours và base↔theirs, rồi so vùng ảnh hưởng. (Bài tập 11.3 — chấp nhận
được nếu bạn làm phiên bản thô hơn: hễ cả hai cùng sửa file thì xung đột cả
file.)

Khi xung đột, **không** chọn bên nào — ghi cả hai vào file, kèm dấu hiệu:

```
<<<<<<< ours
nội dung phía nhánh hiện tại
=======
nội dung phía nhánh được merge vào
>>>>>>> theirs
```

Đáp án câu hỏi thứ tư: ba dòng marker này chỉ là **văn bản thường** được chèn
vào file trên đĩa. Không có trạng thái ma thuật nào — Git chỉ ghi file như
vậy rồi dừng lại và bảo bạn tự xử. Bạn sửa file, xoá marker, rồi commit. Điều
duy nhất Git ghi nhớ thêm là "đang giữa chừng một merge" (trong `MERGE_HEAD`)
để commit tiếp theo biết mà ghi **hai** parent.

---

## 11.5. Luồng đầy đủ

```
tinigit merge <nhánh>
    │
    ├─ ours   = resolve_head(repo)
    ├─ theirs = read_ref(repo, "refs/heads/<nhánh>")
    ├─ base   = merge_base(repo, ours, theirs)
    │
    ├─ nếu base == theirs:  in "Already up to date."  → DỪNG
    ├─ nếu base == ours:    write_ref(nhánh hiện tại, theirs)
    │                       khôi phục worktree        → DỪNG (fast-forward)
    │
    ├─ merge ba chiều tree(base) / tree(ours) / tree(theirs)
    │
    ├─ nếu CÓ xung đột:
    │      ghi file kèm marker ra worktree
    │      ghi .tinigit/MERGE_HEAD = theirs
    │      in danh sách file xung đột, exit 1        → DỪNG
    │
    └─ nếu KHÔNG xung đột:
           ghi worktree đã merge
           tree_sha = write_tree(worktree)
           commit với parents = [ours, theirs]       ← HAI parent
           write_ref(nhánh hiện tại, commit_sha)
```

Dòng gần cuối là lúc quyết định thiết kế ở
[Chương 5](05-commit.md#54-thiết-kế-commitpy) — `parents` là **list** — trả
công lần cuối. Merge commit không phải một loại object đặc biệt; nó chỉ là
commit có hai dòng `parent`.

Sau khi giải quyết xung đột bằng tay, `tinigit commit` phải kiểm tra
`MERGE_HEAD`: nếu file đó tồn tại, commit lấy `[HEAD, MERGE_HEAD]` làm
parents và xoá file đó đi.

---

## 11.6. Kiểm chứng

```bash
mkdir /tmp/merge-lab && cd /tmp/merge-lab && tinigit init

printf 'dong 1\ndong 2\ndong 3\n' > a.txt
tinigit commit -m "base"
tinigit branch feature

# ours sửa dòng 1
printf 'DONG 1 (master)\ndong 2\ndong 3\n' > a.txt
tinigit commit -m "master sua dong 1"

# theirs sửa dòng 3
tinigit checkout feature --force
printf 'dong 1\ndong 2\nDONG 3 (feature)\n' > a.txt
tinigit commit -m "feature sua dong 3"

tinigit checkout master --force
$ tinigit merge feature
Merge made by the 3-way strategy.

$ cat a.txt
DONG 1 (master)
dong 2
DONG 3 (feature)              # cả hai thay đổi cùng tồn tại
```

Trường hợp xung đột — cả hai sửa **cùng** một dòng:

```bash
$ tinigit merge feature
CONFLICT (content): Merge conflict in a.txt
Automatic merge failed; fix conflicts and then commit the result.

$ cat a.txt
<<<<<<< ours
phien ban cua master
=======
phien ban cua feature
>>>>>>> theirs
```

Fast-forward:

```bash
$ tinigit merge feature
Updating a1b2c3d..e4f5a6b
Fast-forward
$ tinigit log | grep -c ^commit    # KHÔNG có commit merge mới
```

Chạy đúng kịch bản đó bằng `git` bên cạnh và so từng bước — đặc biệt là số
commit sau fast-forward và nội dung file sau khi merge thành công.

`tests/test_ch11_merge.py`:

```python
from tinigit.repository import Repository
from tinigit import objects, commit, merge

WHEN, AUTHOR = "1700000000 +0700", "Alice <a@b.c>"


def _c(repo, parents, msg):
    t = objects.write_object(repo, b"", "tree")
    return commit.write_commit(repo, t, parents, AUTHOR, msg, when=WHEN)


def test_merge_base_of_diverged_branches(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    c1 = _c(repo, None, "c1")
    c2 = _c(repo, c1, "c2")
    ours = _c(repo, c2, "ours")
    theirs = _c(repo, c2, "theirs")

    assert merge.merge_base(repo, ours, theirs) == c2


def test_merge_base_is_ours_when_fast_forward(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    c1 = _c(repo, None, "c1")
    c2 = _c(repo, c1, "c2")

    assert merge.merge_base(repo, c1, c2) == c1     # → fast-forward


def test_unrelated_histories_have_no_base(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    a = _c(repo, None, "a")
    b = _c(repo, None, "b")

    assert merge.merge_base(repo, a, b) is None


def test_three_way_content_merge():
    base   = "1\n2\n3\n"
    ours   = "MOT\n2\n3\n"
    theirs = "1\n2\nBA\n"

    merged, conflict = merge.merge_content(base, ours, theirs)
    assert not conflict
    assert merged == "MOT\n2\nBA\n"


def test_conflict_produces_markers():
    merged, conflict = merge.merge_content("1\n", "ours\n", "theirs\n")
    assert conflict
    assert "<<<<<<<" in merged and "=======" in merged and ">>>>>>>" in merged
```

---

## 11.7. Đối chiếu Git thật

| Điểm | Git thật | tinigit |
|---|---|---|
| Chiến lược | `ort` (mặc định), `recursive`, `octopus`, `ours`... | Một chiến lược ba chiều |
| Nhiều merge base | Merge các base thành base ảo (recursive) | Lấy base đầu tiên tìm được |
| Merge > 2 nhánh | `octopus` | Không |
| Theo dõi rename khi merge | Có | Không |
| Trạng thái giữa chừng | `MERGE_HEAD`, `MERGE_MSG`, index có nhiều stage | Chỉ `MERGE_HEAD` |
| `--abort` | Có | Bài tập 11.5 |
| `merge.conflictStyle=diff3` | Hiện cả nội dung base giữa hai marker | Bài tập 11.4 |

Chế độ `diff3` ở dòng cuối rất đáng làm: thấy được **base** giúp giải quyết
xung đột dễ hơn nhiều, vì bạn biết mỗi bên đã đổi *cái gì* thay vì chỉ thấy
hai kết quả cuối.

---

## Bài tập

**11.1 — `merge_base`.** Dùng lại `walk_commits`. Nhớ trả `None` cho hai lịch
sử không liên quan.

**11.2 — Fast-forward và "already up to date".** Bắt hai trường hợp này
**trước** khi làm bất cứ việc gì khác — chúng chiếm phần lớn số lần merge
trong thực tế.

**11.3 — `merge_content(base, ours, theirs) -> (text, có_xung_đột)`.** Bắt
đầu bằng phiên bản thô (cả hai sửa → xung đột cả file), rồi nâng cấp lên mức
khối dòng bằng `difflib.SequenceMatcher`.

**11.4 — Marker kiểu `diff3`.** Thêm phần base:

```
<<<<<<< ours
...
||||||| base
...
=======
...
>>>>>>> theirs
```

**11.5 — `tinigit merge --abort`.** Xoá `MERGE_HEAD` và khôi phục worktree về
commit HEAD. Chỉ vài dòng, vì `checkout` đã có sẵn.

**11.6 — Xung đột cấp file.** Xử lý các trường hợp: modify/delete, cả hai
cùng thêm file cùng tên với nội dung khác nhau, một bên đổi file thành thư
mục. In thông báo rõ ràng cho từng loại.

**11.7 (Nâng cao — nhiều merge base)** — Dựng một lịch sử có hai merge base
ngang hàng (gợi ý: hai lần merge chéo nhau). Chứng minh bằng test rằng thuật
toán ở mục 11.3 cho kết quả phụ thuộc thứ tự duyệt. Rồi cài chiến lược
recursive: merge các base lại thành base ảo.

**11.8 (Hiểu mô hình)** — Sau một merge thành công, chạy
`tinigit cat-file -p <sha merge commit>`. Có mấy dòng `parent`? Thứ tự của
chúng có ý nghĩa gì? (Gợi ý: `HEAD^1` và `HEAD^2` trong Git thật.)

---

## Tóm tắt

- Merge cần **ba** phiên bản: base, ours, theirs. Thiếu base thì không biết
  ai đã đổi.
- Bảng năm dòng ở mục 11.2 *là* thuật toán merge.
- **Merge base** = tổ tiên chung gần nhất; tìm bằng chính `walk_commits` của
  Chương 9.
- Hai trường hợp phải bắt trước: `base == theirs` (đã merge rồi) và
  `base == ours` (**fast-forward** — chỉ dời ref, không tạo commit).
- Merge cũng có hai tầng: mức file (so SHA) rồi mức dòng (chỉ khi cả hai cùng
  sửa).
- Sửa **hai khối dòng khác nhau** → tự merge được. Đụng **cùng một khối** →
  xung đột.
- Conflict marker chỉ là **văn bản thường** ghi vào file; trạng thái duy nhất
  được lưu là `MERGE_HEAD`.
- Merge commit = commit có **hai** dòng `parent`. Không phải loại object mới.

---

[← Chương 10: Diff](10-diff.md) | [Mục lục](MUC-LUC.md) | [Chương 12: Remote →](12-remote.md)
