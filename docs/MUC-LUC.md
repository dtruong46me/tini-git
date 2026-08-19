# tini-git — Xây lại Git từ con số 0

> Một khoá học 16 chương: mỗi chương thêm **đúng một khái niệm Git**, cài
> đặt nó bằng Python, rồi đối chiếu kết quả với `git` thật cho tới khi hai
> bên khớp từng byte.

---

## Khoá học này dành cho ai

Bạn dùng Git mỗi ngày: `add`, `commit`, `push`, thỉnh thoảng `rebase` và cầu
nguyện. Bạn biết *dùng*, nhưng khi có người hỏi "commit thực chất lưu cái
gì?", "vì sao `checkout` một repo 1GB chỉ mất một giây?", "detached HEAD
nghĩa là gì?" thì câu trả lời vẫn mơ hồ.

Cách chữa nhanh nhất không phải là đọc thêm tài liệu. Là **viết lại nó**.

Sau 16 chương, bạn sẽ có một chương trình tên `tinigit` làm được:

```bash
tinigit init
tinigit hash-object file.txt
tinigit commit -m "first"
tinigit branch feature
tinigit checkout feature
tinigit log
tinigit diff <sha1> <sha2>
tinigit merge feature
```

và quan trọng hơn: bạn sẽ biết **chính xác** mỗi lệnh đó ghi những byte nào
xuống đĩa.

---

## Nguyên tắc xuyên suốt

**1. Mỗi chương một khái niệm.** Không nhảy cóc. Chương 5 không được đụng
tới branch, dù rất muốn.

**2. Định dạng trên đĩa giống hệt Git thật.** Đây là ràng buộc quan trọng
nhất của khoá học. Nhờ nó, bạn luôn có một "đáp án" để đối chiếu:

```bash
$ tinigit hash-object hello.txt
ce013625030ba8dba906f756967f9e9ca394464a
$ git hash-object hello.txt
ce013625030ba8dba906f756967f9e9ca394464a     # phải trùng
```

Không có test nào giá trị bằng dòng thứ hai đó.

**3. Đúng và dễ hiểu trước, nhanh sau.** Tối ưu hiệu năng là Chương 15,
không phải Chương 3.

---

## Bản đồ khoá học

```
   Chương 0     Dựng sân chơi (môi trường, package, CLI, pytest)
       │
   Chương 1     MÔ HÌNH OBJECT — lý thuyết, không code
       │        blob · tree · commit · ref/HEAD
       │
   ┌───┴──────────── PHẦN I: KHO OBJECT ─────────────┐
   │  Chương 2   Repository — .tinigit/ nằm ở đâu     │
   │  Chương 3   Blob — kho content-addressable       │
   │  Chương 4   Tree — chụp ảnh một thư mục          │
   │  Chương 5   Commit — gắn ảnh chụp vào lịch sử    │
   └───┬───────────────────────────────────────────────┘
       │
   ┌───┴──────────── PHẦN II: CON TRỎ ────────────────┐
   │  Chương 6   HEAD & refs — "tôi đang ở đâu"        │
   │  Chương 7   Branch — nhánh chỉ là một file        │
   │  Chương 8   Checkout — dựng lại thư mục từ tree   │
   └───┬───────────────────────────────────────────────┘
       │
   ┌───┴──────────── PHẦN III: ĐỌC LỊCH SỬ ───────────┐
   │  Chương 9   Log — đi ngược chuỗi parent           │
   │  Chương 10  Diff — so hai ảnh chụp                │
   │  Chương 11  Merge — tổ tiên chung & ba chiều      │
   └───┬───────────────────────────────────────────────┘
       │
   ┌───┴──────────── PHẦN IV: MỞ RỘNG ────────────────┐
   │  Chương 12  Remote — push/pull giữa hai thư mục   │
   │  Chương 13  Garbage collection — dọn rác          │
   │  Chương 14  Packfile — nén kho object             │
   │  Chương 15  Hiệu năng — đo trước, tối ưu sau      │
   └───────────────────────────────────────────────────┘
```

Chú ý chiều mũi tên: **mọi thứ đứng trên Chương 3–5**. Blob, tree, commit là
ba viên gạch; mười chương còn lại chỉ là các cách khác nhau để tạo, đi theo,
hoặc trỏ lại vào ba viên gạch đó.

---

## Mục lục

### Nhập môn

| Chương | Nội dung | Bạn sẽ viết | Thời lượng |
|---|---|---|---|
| [Ch. 0](00-bat-dau.md) | Bắt đầu — dựng sân chơi | `pyproject.toml`, `cli.py`, `tests/` | ~45 phút |
| [Ch. 1](01-mo-hinh-object.md) | Mô hình object của Git | (không code — mổ xẻ `.git` thật) | ~1.5 giờ |

### Phần I — Kho object

| Chương | Nội dung | Bạn sẽ viết | Trạng thái |
|---|---|---|---|
| [Ch. 2](02-repository.md) | Repository — `.tinigit/`, `init`, `find` | `repository.py` | Xong |
| [Ch. 3](03-blob-va-kho-object.md) | Blob & kho content-addressable | `objects.py` | Xong |
| [Ch. 4](04-tree.md) | Tree — ảnh chụp thư mục | `tree.py` | Chưa làm |
| [Ch. 5](05-commit.md) | Commit — lịch sử | `commit.py` | Chưa làm |

### Phần II — Con trỏ

| Chương | Nội dung | Bạn sẽ viết | Trạng thái |
|---|---|---|---|
| [Ch. 6](06-head-va-refs.md) | HEAD & refs, `tinigit status` | `refs.py` | Chưa làm |
| [Ch. 7](07-branch.md) | Branch — tạo/liệt kê/xoá | `branch.py` | Chưa làm |
| [Ch. 8](08-checkout.md) | Checkout — khôi phục working directory | `checkout.py` | Chưa làm |

### Phần III — Đọc lịch sử

| Chương | Nội dung | Bạn sẽ viết | Trạng thái |
|---|---|---|---|
| [Ch. 9](09-log.md) | Log — đi ngược chuỗi parent | `log.py` | Chưa làm |
| [Ch. 10](10-diff.md) | Diff — so hai tree | `diff.py` | Chưa làm |
| [Ch. 11](11-merge.md) | Merge — merge base & ba chiều | `merge.py` | Chưa làm |

### Phần IV — Mở rộng

| Chương | Nội dung | Bạn sẽ viết | Trạng thái |
|---|---|---|---|
| [Ch. 12](12-remote.md) | Remote — push/pull cục bộ | `remote.py` | Chưa làm |
| [Ch. 13](13-gc.md) | Garbage collection | `gc.py` | Chưa làm |
| [Ch. 14](14-packfile.md) | Packfile — `.pack` / `.idx` | `packfile.py` | Chưa làm |
| [Ch. 15](15-hieu-nang.md) | Hiệu năng — profiling & cache | `benchmarks/` | Chưa làm |

### Phụ lục

| | Nội dung |
|---|---|
| [A](phu-luc-a-dac-ta.md) | **Đặc tả** — định dạng byte chính xác & bảng đối số CLI. Tra cứu khi cài đặt. |
| [B](phu-luc-b-doi-chieu-git.md) | **Đối chiếu Git thật** — bộ lệnh plumbing dùng để kiểm chứng từng chương. |
| [C](phu-luc-c-xuat-ban.md) | **Xuất bản lên PyPI** — quy trình phát hành. |

---

## Phạm vi: cái khoá học này KHÔNG làm

Nói rõ từ đầu để bạn không chờ đợi nhầm. `tinigit` cố tình bỏ qua:

| Bỏ qua | Lý do |
|---|---|
| **Giao thức mạng** (`git://`, SSH, HTTP) | "Remote" trong khoá này là một thư mục khác trên cùng máy. Giao thức mạng không dạy thêm gì về mô hình object. |
| **Index / staging area đầy đủ** | Không có `git add -p`, không có partial staging. Ta commit thẳng từ working directory. |
| **`rebase`, `cherry-pick`, `stash`, submodule, hook** | Đều là tổ hợp của những thứ đã học ở Chương 1–11. Học xong bạn tự viết được. |
| **Bit quyền file đầy đủ** | Chỉ phân biệt `100644` / `100755` / `40000`. |
| **Hiệu năng** trước Chương 15 | Đúng trước, nhanh sau. |

Đây là dự án **học tập**. Đừng dùng `tinigit` để quản lý mã nguồn thật —
dùng `git`, và giờ thì bạn hiểu nó.

---

## Nhịp làm việc mỗi chương

Lặp lại y hệt suốt 16 chương:

```
đọc lý thuyết  →  viết code  →  chạy demo/scratch_x.py  →  đối chiếu `git`
      ↑                                                          │
      └──────────────── sai thì quay lại ────────────────────────┘
                                  │ khớp
                                  ▼
                       viết pytest chốt hành vi  →  chương tiếp theo
```

Chi tiết hai lớp kiểm chứng (`demo/` và kịch bản CLI) nằm ở
[Chương 0 mục 0.7](00-bat-dau.md#07-hai-lớp-kiểm-chứng).

---

[Chương 0: Bắt đầu →](00-bat-dau.md)
