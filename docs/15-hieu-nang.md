# Chương 15 — Hiệu năng: đo trước, tối ưu sau

> **Mục tiêu**: dựng benchmark, tìm nút thắt **bằng số liệu**, và tối ưu đúng
> chỗ. Chương khép lại khoá học.
>
> **Thời lượng**: ~2.5 giờ
> **Bạn sẽ viết**: `benchmarks/`, các bản vá tối ưu
> **Yêu cầu trước**: [Chương 14](14-packfile.md)

---

## 15.1. Vì sao để tới tận bây giờ

Mười bốn chương qua, mỗi lần gặp một chỗ chậm, câu trả lời luôn là "để Chương
15". Đó là chủ ý.

Tối ưu sớm gây ba thiệt hại cụ thể:

| Thiệt hại | Ví dụ ngay trong dự án này |
|---|---|
| **Làm code khó hiểu** | Một `read_object` có cache, có pack, có lazy-load thì không còn dạy được ý tưởng CAS nữa. |
| **Tối ưu nhầm chỗ** | Bạn đoán `hashlib` là nút thắt, tối ưu nó, rồi phát hiện 95% thời gian nằm ở `os.listdir` và `zlib`. |
| **Khoá cứng thiết kế sai** | Cache viết trước khi có packfile gần như chắc chắn phải viết lại sau. |

Bây giờ thì khác: mọi thứ đã chạy đúng, đã có test bảo vệ. Có test rồi thì
tối ưu là an toàn — bạn biết ngay khi làm hỏng thứ gì.

**Quy tắc của chương này: không sửa một dòng nào trước khi có số đo.**

---

## 15.2. Dựng repo để đo

Không đo được trên repo 3 file. Viết một script sinh repo lớn:

```python
# benchmarks/make_repo.py — sinh repo có N commit, M file
```

Ba kịch bản, mỗi cái làm lộ một nút thắt khác nhau:

| Kịch bản | Cấu hình | Làm lộ |
|---|---|---|
| **Nhiều file** | 1 commit, 5.000 file trong 100 thư mục | `write_tree`, `checkout` |
| **Nhiều commit** | 2.000 commit, 10 file | `log`, `walk_commits`, `merge_base` |
| **File lớn** | 50 commit, một file 5MB sửa vài dòng mỗi lần | `read_object`, `zlib`, packfile |

---

## 15.3. Đo bằng công cụ, không bằng cảm giác

Thư viện chuẩn là đủ:

```bash
# Tổng quan: hàm nào tốn thời gian nhất
python -m cProfile -s cumtime -m tinigit.cli log > /tmp/prof.txt
head -30 /tmp/prof.txt

# Đo một lệnh, lặp nhiều lần
python -m timeit -n 5 -r 3 -s "..." "..."
```

Đọc cột `cumtime` (thời gian tích luỹ, gồm cả hàm con) để tìm **vùng** đáng
ngờ, rồi cột `tottime` (thời gian riêng) để tìm **hàm** đáng sửa.

Trước khi tối ưu, hãy đoán top 3 rồi mới xem kết quả. Bạn sẽ đoán sai, và đó
chính là bài học của chương này.

### Các nút thắt thường gặp trong dự án này

| Nút thắt | Vì sao | Cách chữa |
|---|---|---|
| `read_object` gọi lặp cùng một SHA | `log` đọc lại tree/commit nhiều lần; `merge_base` duyệt lại cả nhánh | **Cache trong bộ nhớ**, khoá theo SHA |
| `write_tree` băm lại mọi file mỗi lần | Không có index, phải đọc toàn bộ worktree | Cache theo `(đường dẫn, mtime, size)` → sha |
| `checkout` ghi lại toàn bộ | Thuật toán ngây thơ ở [Chương 8](08-checkout.md) | Dùng `diff_trees`, chỉ chạm file khác (bài 10.6) |
| `zlib.decompress` | Không tránh được | Cache; và bớt gọi bằng cách so SHA sớm |
| `os.listdir` trên `objects/` | `gc` quét toàn kho | Chỉ quét khi cần |

---

## 15.4. Cache object: dễ nhất, hiệu quả nhất

```python
class Repository:
    def __init__(self, worktree: str):
        ...
        self._object_cache: dict[str, tuple[str, bytes]] = {}
```

```python
def read_object(repo, sha):
    if sha in repo._object_cache:
        return repo._object_cache[sha]
    result = <đường đọc như cũ>
    repo._object_cache[sha] = result
    return result
```

Vì sao cache này **luôn đúng**: object là **bất biến**
([Chương 1](01-mo-hinh-object.md#13-bốn-nguyên-thuỷ)). Một SHA vĩnh viễn ứng
với đúng một nội dung, nên không tồn tại khái niệm "cache cũ". Đây là loại
cache duy nhất không bao giờ cần invalidate — và nó miễn phí đúng vì mô hình
content-addressable.

Lưu ý phải nhớ: cache theo **instance `Repository`**, không phải biến toàn
cục. Test tạo nhiều repo trong cùng một tiến trình; một cache toàn cục sẽ rò
rỉ dữ liệu giữa các repo có SHA trùng — và với CAS thì SHA trùng là chuyện
bình thường.

Với repo lớn, cần giới hạn dung lượng (`functools.lru_cache` hoặc một dict có
giới hạn theo tổng số byte) — nếu không, `tinigit log` trên repo 2GB sẽ nuốt
hết RAM.

---

## 15.5. Cache theo mtime cho `write_tree`

Đây chính là **index** của Git thật, phiên bản tối giản. `.tinigit/cache`:

```
<đường dẫn>\0<mtime>\0<size>\0<sha>\n
```

```
write_tree(repo, path):
    cho mỗi file:
        st = os.stat(file)
        nếu (path, st.st_mtime_ns, st.st_size) khớp cache:
            sha = sha trong cache            # KHÔNG đọc, KHÔNG băm lại
        ngược lại:
            sha = write_object(...)
            cập nhật cache
```

Đây là lúc bạn hiểu vì sao Git có index: nó không phải để "chọn file nào đưa
vào commit" (đó là hệ quả), mà chủ yếu để **khỏi băm lại toàn bộ dự án mỗi
lần bạn gõ `git status`**.

**Lưu ý — cache này CÓ THỂ sai**, khác hẳn cache object. Sửa file trong cùng
một nano-giây với lần stat trước, hoặc một hệ thống file có độ phân giải
mtime thô, sẽ cho kết quả cũ. Git thật xử lý bằng khái niệm "racily clean" và
kiểm tra lại kích thước. Với `tinigit`, hãy để cache này **tắt mặc định** và
bật bằng cờ, hoặc chấp nhận rủi ro có ý thức và ghi rõ trong tài liệu.

Nguyên tắc chung: cache theo **nội dung** (SHA) thì luôn đúng; cache theo
**metadata** (mtime) thì là đánh cược.

---

## 15.6. Kiểm chứng

Quy trình bắt buộc cho mọi thay đổi ở chương này:

```
1. Chạy benchmark, ghi lại số                    (trước)
2. Chạy pytest — phải xanh                       (mốc an toàn)
3. Sửa MỘT thứ
4. Chạy pytest — vẫn phải xanh
5. Chạy lại benchmark, ghi số                    (sau)
6. Nếu không nhanh hơn đáng kể: HOÀN TÁC
```

Bước 6 là bước người ta hay bỏ qua. Một tối ưu không đo được là một khoản nợ
độ phức tạp không có lãi.

Bảng kết quả nên trông như thế này:

| Thao tác | Trước | Sau | Ghi chú |
|---|---|---|---|
| `log` (2.000 commit) | 4.8s | 0.6s | cache object |
| `write-tree` (5.000 file) | 3.2s | 0.4s | cache mtime |
| `checkout` (5.000 file) | 5.1s | 0.3s | chỉ ghi file khác |
| `gc` (50.000 object) | 12s | 11s | không đáng — **hoàn tác** |

Dòng cuối cùng là dòng trung thực nhất, và cũng đáng ghi lại như ba dòng
trên.

---

## Bài tập

**15.1 — `benchmarks/make_repo.py`** sinh được cả ba kịch bản ở mục 15.2.

**15.2 — Hồ sơ trước khi sửa.** Chạy `cProfile` cho `log`, `write-tree`,
`checkout`. Ghi lại top 5 hàm cho mỗi lệnh. **Đoán trước rồi mới xem.**

**15.3 — Cache object** theo instance, có giới hạn dung lượng. Đo lại.

**15.4 — Cache mtime** cho `write_tree`, mặc định tắt. Viết một test **cố
tình** làm nó sai (sửa file mà giữ nguyên mtime bằng `os.utime`) — để chứng
minh bằng code vì sao nó là đánh cược.

**15.5 — Checkout gia tăng** (bài 10.6 nếu chưa làm). Đo.

**15.6 — Bảng kết quả.** Viết `benchmarks/README.md` với bảng như mục 15.6,
kèm **cả những tối ưu bạn đã hoàn tác** và lý do.

**15.7 (Nâng cao)** — Tìm một tối ưu mà `cProfile` **không** thấy được. Gợi
ý: số lần gọi hệ thống (`strace -c`), hoặc số lần đọc đĩa. Đôi khi nút thắt
không phải CPU.

---

## Tóm tắt

- Tối ưu sau cùng, khi đã đúng và đã có test. Test là thứ khiến tối ưu trở
  nên an toàn.
- **Không sửa gì trước khi có số đo.** Trực giác về nút thắt gần như luôn
  sai.
- Cache object **luôn đúng** vì object bất biến — không bao giờ cần
  invalidate. Đó là quà từ mô hình content-addressable.
- Cache mtime (tức index của Git) là **đánh cược**: nhanh hơn nhiều nhưng có
  thể sai. Cache theo nội dung an toàn, cache theo metadata thì không.
- Tối ưu không đo được thì hoàn tác. Ghi lại cả những lần hoàn tác.

---

## Kết thúc khoá học

Bạn vừa xây lại: kho object content-addressable, tree, commit, refs, HEAD,
branch, checkout, log, diff, merge, remote, gc, packfile — và đối chiếu từng
phần với Git thật cho tới khi khớp.

Lần tới khi `git` làm điều gì đó khó hiểu, bạn sẽ không tra Stack Overflow
nữa. Bạn sẽ mở `.git/` ra và đọc.

Muốn đi tiếp:

- **`rebase`** — chỉ là: đọc một dãy commit, áp dụng lại lên một base khác
  (dùng `diff` + `merge` đã có), rồi dời ref. Không có khái niệm mới nào.
- **Index thật** — nâng cấp cache ở mục 15.5 thành một staging area đầy đủ,
  và bạn có `tinigit add`.
- **`bisect`** — tìm kiếm nhị phân trên đồ thị commit, dùng `walk_commits`.
- **Đọc mã nguồn Git thật** — bắt đầu từ `object-file.c`, `tree-walk.c`,
  `commit.c`. Bạn sẽ nhận ra mình vừa viết đúng những thứ đó, chỉ bằng Python
  và ít hơn vài chục trường hợp biên.

---

[← Chương 14: Packfile](14-packfile.md) | [Mục lục](MUC-LUC.md)
