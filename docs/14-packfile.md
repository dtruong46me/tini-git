# Chương 14 — Packfile: gói kho object lại

> **Mục tiêu**: hiểu vì sao loose object không đủ, và tự viết một định dạng
> gói + chỉ mục đơn giản có delta.
>
> **Thời lượng**: ~4 giờ (chương khó nhất về mặt cài đặt)
> **Bạn sẽ viết**: `src/tinigit/packfile.py`
> **Yêu cầu trước**: [Chương 13](13-gc.md)

---

## 14.1. Vấn đề với loose object

Mô hình ở [Chương 3](03-blob-va-kho-object.md) — một object một file — đơn
giản và dễ hiểu, nhưng trả giá ở quy mô lớn:

| Vấn đề | Chi tiết |
|---|---|
| **Lãng phí không gian** | Hệ thống file cấp phát theo block (thường 4KB). Một object 40 byte vẫn chiếm trọn một block. Repo có 100.000 object nhỏ tốn ~400MB cho vài chục MB dữ liệu thật. |
| **Chậm khi duyệt** | Đọc 100.000 file rời rạc chậm hơn nhiều lần đọc một file lớn liền mạch. |
| **Không nén xuyên object** | Sửa một dòng trong file 1MB → object mới **1MB** nữa. zlib nén *trong* từng object, nhưng hai phiên bản gần như giống hệt nhau lại chẳng chia sẻ được gì. |

Dòng cuối là vấn đề lớn nhất. Chính nó khiến Git — vốn "lưu ảnh chụp toàn
bộ" — vẫn không phình to. Câu trả lời là **delta**: lưu một phiên bản đầy đủ,
các phiên bản khác chỉ lưu **phần khác biệt** so với nó.

**Lưu ý — delta là chuyện của tầng LƯU TRỮ, không phải tầng mô hình.** Đây là
điểm hay bị hiểu lầm nhất về Git. Ở tầng khái niệm, mỗi commit vẫn trỏ tới
một tree đầy đủ, mỗi blob vẫn là toàn bộ nội dung file
([Chương 1](01-mo-hinh-object.md)). Packfile chỉ là cách *cất* chúng cho gọn.
`read_object` vẫn trả về nội dung đầy đủ — mọi thứ bạn viết từ Chương 4 tới
13 không cần biết packfile tồn tại.

---

## 14.2. Hai file

```
.tinigit/objects/pack/
├── pack-<sha>.pack      # dữ liệu: các object nối đuôi nhau, có thể là delta
└── pack-<sha>.idx       # chỉ mục: sha -> vị trí byte trong .pack
```

Cần `.idx` vì `.pack` không tra cứu ngẫu nhiên được — object nằm nối đuôi
nhau với độ dài thay đổi. Chỉ mục cho phép nhảy thẳng tới đúng offset thay vì
quét tuần tự.

### Định dạng đề xuất cho `tinigit`

Định dạng packfile thật của Git rất chặt (varint, delta có mã lệnh copy/insert,
ofs-delta, CRC, fanout table 256 phần tử). Cài lại đúng chuẩn là một dự án
riêng. Với khoá học, hãy tự thiết kế một định dạng **đơn giản hơn nhưng cùng
ý tưởng**:

```
.pack:
    magic  "TPCK"                     4 byte
    version                           4 byte, big-endian
    số object                         4 byte, big-endian
    [với mỗi object:]
        loại        1 byte            1=blob 2=tree 3=commit 4=delta
        độ dài dữ liệu (đã nén)       4 byte
        nếu là delta: sha gốc         20 byte
        dữ liệu (zlib)                n byte

.idx:
    magic  "TIDX"                     4 byte
    số mục                            4 byte
    [sắp theo sha:]
        sha thô                      20 byte
        offset trong .pack            4 byte
```

Sắp `.idx` theo SHA để tra cứu bằng **tìm kiếm nhị phân**, không phải quét
tuyến tính. Đây chính là lý do Git có bảng fanout: bước nhảy đầu tiên của
tìm kiếm nhị phân, làm sẵn.

**Lưu ý — đây là định dạng RIÊNG của bạn, không tương thích Git.** Đây là
chương đầu tiên (và duy nhất) mà nguyên tắc "khớp từng byte với Git" bị buông
bỏ, một cách có ý thức: cái giá để tương thích quá cao so với thứ học được
thêm. Đổi lại, bạn mất công cụ đối chiếu — nên test ở chương này phải tự
đứng vững (xem mục 14.5).

---

## 14.3. Chọn delta base

Câu hỏi khó nhất: object nào nên lưu delta so với object nào?

Git dùng một heuristic: sắp object theo (loại, đường dẫn, kích thước giảm
dần), rồi thử delta trong một "cửa sổ trượt" vài chục object gần nhau. Trực
giác: hai phiên bản của **cùng một file** thường gần nhau sau khi sắp như
vậy.

Phiên bản đủ dùng cho khoá học:

```
1. Gom object theo loại.
2. Trong nhóm blob, sắp theo kích thước giảm dần.
3. Với mỗi object, thử delta với vài object liền trước (cửa sổ ~10).
4. Chọn base cho delta NHỎ NHẤT; nếu delta ≥ 50% kích thước gốc, lưu đầy đủ.
5. CẤM delta lồng nhau quá sâu (giới hạn độ sâu ~5).
```

**Bước 5 là bắt buộc, không phải tối ưu.** Nếu A là delta của B, B là delta
của C..., đọc A phải giải nén cả chuỗi. Chuỗi dài 50 nghĩa là mỗi lần
`read_object` phải làm 50 lần việc. Git giới hạn độ sâu ở 50 và có
`pack.depth` để chỉnh.

Tính delta: `difflib.SequenceMatcher(...).get_opcodes()` là đủ, mã hoá thành
danh sách lệnh `copy(offset, length)` / `insert(bytes)`. Đây đúng là ý tưởng
của định dạng delta Git thật, chỉ khác cách đóng gói byte.

---

## 14.4. Đọc: `read_object` phải học thêm một đường

Đây là thay đổi duy nhất chạm tới code cũ:

```
read_object(repo, sha):
    nếu tồn tại objects/<sha[:2]>/<sha[2:]>:
        <đường cũ — loose object>
    ngược lại:
        cho mỗi file .idx trong objects/pack/:
            offset = tra_cứu(idx, sha)          # tìm kiếm nhị phân
            nếu tìm thấy:
                return đọc_từ_pack(pack, offset)
        raise "Object not found"
```

```
đọc_từ_pack(pack, offset):
    đọc header của object tại offset
    nếu loại != delta:  return (loại, zlib.decompress(dữ liệu))

    (loại_gốc, dữ_liệu_gốc) = read_object(repo, sha_gốc)      # ĐỆ QUY
    return (loại_gốc, áp_dụng_delta(dữ_liệu_gốc, delta))
```

Vì `read_object` giữ nguyên chữ ký và ngữ nghĩa, **toàn bộ Chương 4–13 chạy
y như cũ, không sửa một dòng**. Đó là phần thưởng cho ranh giới module đã đặt
ở [Chương 3](03-blob-va-kho-object.md#34-cài-đặt): chỉ một chỗ biết object
được cất ra sao.

Đáng thêm một **bộ nhớ đệm** cho các base đã giải nén — một chuỗi delta sâu
sẽ giải nén cùng một base nhiều lần. Đây cũng là mục tiêu của
[Chương 15](15-hieu-nang.md).

---

## 14.5. Kiểm chứng

Không có `git` để đối chiếu ở chương này, nên test phải tự đứng vững. Bất
biến quan trọng nhất:

> Với **mọi** object, `read_object` sau khi pack phải trả về **đúng** thứ nó
> trả về trước khi pack.

```python
def test_pack_roundtrip_preserves_everything(tmp_path):
    repo = <repo có vài chục object đủ loại>

    before = {sha: objects.read_object(repo, sha) for sha in all_objects(repo)}

    packfile.pack_all(repo)                    # gói + xoá loose object

    for sha, expected in before.items():
        assert objects.read_object(repo, sha) == expected


def test_pack_is_smaller(tmp_path):
    """Nhiều phiên bản gần giống nhau của một file lớn phải nén tốt."""
    ...

def test_delta_chain_depth_is_bounded(tmp_path):
    ...

def test_idx_lookup_finds_every_object(tmp_path):
    ...
```

Bổ sung một test **fuzz**: sinh ngẫu nhiên vài trăm blob (một số gần giống
nhau, một số nhị phân, một số rỗng), pack lại, rồi kiểm tra roundtrip toàn
bộ. Với định dạng nhị phân tự thiết kế, fuzz bắt lỗi biên tốt hơn hẳn test
viết tay.

Và đo thử con số thật:

```bash
$ du -sh .tinigit/objects
4.2M
$ tinigit gc                    # pack + prune
$ du -sh .tinigit/objects
340K
```

---

## 14.6. Đối chiếu Git thật

| Điểm | Git thật | tinigit |
|---|---|---|
| Định dạng | Chuẩn packfile v2 (varint, ofs-delta, ref-delta) | Định dạng riêng, đơn giản hoá |
| Chỉ mục | `.idx` v2 có fanout 256 + CRC | Mảng sắp xếp + tìm kiếm nhị phân |
| Chọn base | Cửa sổ trượt + heuristic đường dẫn/kích thước | Cửa sổ đơn giản |
| Độ sâu delta | Mặc định 50 (`pack.depth`) | ~5 |
| Bitmap reachability | Có, tăng tốc clone/fetch | Không |
| Truyền qua mạng | Gửi thẳng packfile | Chép loose object ([Chương 12](12-remote.md)) |
| Multi-pack index | Có | Không |

---

## Bài tập

**14.1 — Pack không delta.** Trước hết gói toàn bộ object mà **không** dùng
delta, chỉ nén từng cái. Viết `.idx` và làm `read_object` đọc được từ pack.
Roundtrip phải xanh. Đây là 70% công việc, và nó độc lập với phần delta.

**14.2 — Xoá loose object sau khi pack**, và cập nhật `gc` để gọi pack.

**14.3 — Delta.** Thêm loại object thứ tư, có giới hạn độ sâu.

**14.4 — Đo.** Tạo repo có 50 phiên bản của một file 100KB (mỗi lần sửa vài
dòng). So dung lượng trước/sau pack. Con số đó chính là lý do packfile tồn
tại.

**14.5 — Bộ nhớ đệm base** cho chuỗi delta. Đo lại thời gian
`tinigit log` sau khi thêm.

**14.6 (Nâng cao)** — Đọc `Documentation/gitformat-pack.txt` trong mã nguồn
Git, rồi viết một hàm **chỉ đọc** một packfile thật của Git (`.git/objects/pack/*.pack`).
Không cần ghi. Làm được là bạn đã hiểu định dạng lưu trữ thật của Git.

---

## Tóm tắt

- Loose object lãng phí block, chậm khi duyệt, và **không nén xuyên object**.
- Packfile = một `.pack` (dữ liệu, có delta) + một `.idx` (sha → offset, sắp
  xếp để tìm nhị phân).
- **Delta thuộc tầng lưu trữ**, không thuộc mô hình. Ở tầng khái niệm mỗi
  blob vẫn là nội dung đầy đủ.
- Phải **giới hạn độ sâu chuỗi delta**, nếu không mỗi lần đọc phải giải nén
  cả chuỗi.
- Chỉ `read_object` cần biết packfile tồn tại — Chương 4–13 không sửa một
  dòng. Đó là phần thưởng của ranh giới module.
- Đây là chương duy nhất buông nguyên tắc "khớp từng byte với Git", một cách
  có ý thức — nên test roundtrip và fuzz phải gánh vai trò của việc đối chiếu.

---

[← Chương 13: Garbage collection](13-gc.md) | [Mục lục](MUC-LUC.md) | [Chương 15: Hiệu năng →](15-hieu-nang.md)
