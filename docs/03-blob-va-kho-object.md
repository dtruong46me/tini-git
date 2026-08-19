# Chương 3 — Blob: kho object content-addressable

> **Mục tiêu**: biến bất kỳ chuỗi byte nào thành một object có địa chỉ là
> SHA-1 của chính nó, lưu xuống đĩa, và đọc ngược lại — khớp **từng byte**
> với Git thật.
>
> **Thời lượng**: ~3 giờ
> **Bạn sẽ viết**: `src/tinigit/objects.py`, lệnh `hash-object` và `cat-file`
> **Yêu cầu trước**: [Chương 2](02-repository.md)

---

## 3.1. Câu hỏi mở đầu

Đây là chương quan trọng nhất của cả khoá. Tree (Chương 4) và commit (Chương
5) đều chỉ là "bytes có cấu trúc" được nhét vào đúng cái kho bạn sắp viết.

Câu hỏi dẫn đường:

- Vì sao SHA lại tính trên `"blob 6\0hello\n"` chứ không phải `"hello\n"`?
  Cái header đó để làm gì?
- SHA tính **trước** hay **sau** khi nén?
- Nếu file trên đĩa của tôi và của Git khác nhau từng byte, mà SHA vẫn giống
  nhau — thế là đúng hay sai?
- Ghi cùng một nội dung hai lần thì có ghi đè không? Có sao không?

---

## 3.2. Ba hàm, và luồng dữ liệu

Cả module chỉ có ba hàm public:

```
        data: bytes  +  obj_type: "blob" | "tree" | "commit"
                     │
                     ▼
        ┌────────────────────────────┐
        │        hash_object()       │   chỉ tính SHA, KHÔNG đụng đĩa
        │   data, obj_type -> sha    │
        └────────────┬───────────────┘
                     │ sha dùng làm đường dẫn khi ghi
                     ▼
        ┌────────────────────────────┐
        │        write_object()      │   nén + ghi xuống đĩa
        │ repo, data, obj_type -> sha│
        └────────────┬───────────────┘
                     │  .tinigit/objects/<sha[:2]>/<sha[2:]>
                     ▼
        ┌────────────────────────────┐
        │        read_object()       │   đọc + giải nén + tách header
        │ repo, sha -> (type, data)  │
        └────────────────────────────┘
```

| Hàm | Đụng đĩa? | Vì sao tách riêng |
|---|---|---|
| `hash_object` | Không | Có lúc ta chỉ muốn **biết** SHA sẽ là gì mà không lưu (Git thật: `git hash-object` không có `-w`). Tách ra cũng làm nó test được độc lập: đưa bytes vào, so SHA với `git hash-object` — không cần dựng cả một repo. |
| `write_object` | Ghi | Gọi `hash_object` để lấy tên file, rồi mới nén và ghi. |
| `read_object` | Đọc | Phép nghịch đảo của `write_object`. |

Ba hàm này là **nơi duy nhất** trong toàn dự án biết tới `hashlib` và `zlib`.
Từ Chương 4 trở đi, không module nào được import hai thứ đó nữa.

---

## 3.3. Định dạng object

Đây là phần cần thuộc lòng.

```
        header                       data
   ┌──────────────────┐   ┌──────────────────────────┐
   │ "blob" " " "6" \0│ + │      "hello\n"           │
   └──────────────────┘   └──────────────────────────┘
                     │
        ┌────────────┴─────────────┐
        │                          │
        ▼                          ▼
   SHA-1(...)                zlib.compress(...)
        │                          │
   ce013625...              bytes lưu ra đĩa
   (tên file)               (nội dung file)
```

Bằng pseudo-code:

```
encode(data, obj_type):
    header = f"{obj_type} {len(data)}\0"     # vd: "blob 6\0"
    return header + data                      # CHƯA nén

sha           = SHA1( encode(data, obj_type) )     # hash trên bản CHƯA nén
bytes_on_disk = zlib.compress( encode(data, obj_type) )
path          = repo.gitdir_path("objects", sha[:2], sha[2:])
```

### Vì sao có header?

Ba lý do, xếp theo độ quan trọng:

**1. Phân biệt loại object.** Không có header, một blob chứa đúng bytes của
một tree sẽ băm ra cùng SHA với chính tree đó — hai thứ khác hẳn nhau lại
dùng chung một địa chỉ. Header đưa `obj_type` vào phần được băm, nên
`blob "abc"` và `commit "abc"` chắc chắn khác SHA.

**2. Biết loại object mà không cần ngữ cảnh.** Khi `read_object` mở một file
trong `objects/`, không có gì khác cho nó biết đây là blob hay commit — trừ
header. Đó là lý do `git cat-file -t <sha>` trả lời được ngay.

**3. Biết độ dài để kiểm tra tính toàn vẹn.** Nếu số byte sau `\0` không khớp
với số ghi trong header, dữ liệu đã hỏng.

### Vì sao hash TRƯỚC khi nén?

Vì mức nén (level 1..9) là một **lựa chọn triển khai**, không phải một phần
của nội dung. Nếu hash trên bản đã nén, cùng một file có thể ra SHA khác nhau
tuỳ phiên bản zlib hoặc tuỳ mức nén — phá tan tính content-addressable.

Bằng chứng sống, và cũng là đáp án cho câu hỏi thứ ba ở mục 3.1. So sánh file
mà Git thật đã ghi với file mà Python ghi cho cùng nội dung:

```
git bytes : 7801 4bca c94f 5230 63c8 48cd c9c9 e702 001d c504 14
Python    : 789c 4bca c94f 5230 63c8 48cd c9c9 e702 001d c504 14
                ↑↑
       khác nhau đúng 2 byte đầu (header của zlib)
```

Git dùng mức nén 1 cho loose object; `zlib.compress()` của Python mặc định
mức 6. **Bytes trên đĩa khác nhau — và điều đó hoàn toàn không sao.** Cái
phải trùng là:

- SHA (tên file), vì nó tính trên bản chưa nén;
- kết quả `zlib.decompress(...)`, tức nội dung thật.

Đây là bài học lớn: hai kho object "tương thích" nghĩa là **giải nén ra cùng
bytes**, chứ không phải "file giống nhau từng bit".

### Vì sao chẻ đường dẫn `sha[:2]/sha[2:]`

Thuần tuý vì hệ thống file. Một repo lớn có hàng trăm nghìn object; một thư
mục chứa ngần ấy file phẳng sẽ làm `ls`, `readdir` và cache của hệ điều hành
ì ạch. Chẻ theo 2 ký tự hex đầu → tối đa 256 thư mục con, mỗi cái vài nghìn
file. Không ảnh hưởng gì tới SHA hay ngữ nghĩa.

---

## 3.4. Cài đặt

`src/tinigit/objects.py`:

```python
"""Content-addressable object store: hashing, writing, and reading objects."""

import hashlib
import os
import zlib
from typing import Literal, cast

from tinigit.repository import Repository

ObjectType = Literal["blob", "tree", "commit"]


def _encode(data: bytes, obj_type: ObjectType) -> bytes:
    """Ghép header Git-style vào trước `data`. Đây là chuỗi được đem đi
    hash, và (sau khi nén) là chuỗi được ghi ra đĩa — không bao giờ là
    `data` trần."""
    header = f"{obj_type} {len(data)}\0".encode()
    return header + data


def hash_object(data: bytes, obj_type: ObjectType) -> str:
    """SHA-1 (40 ký tự hex) của header + data. Không đụng tới đĩa."""
    return hashlib.sha1(_encode(data, obj_type)).hexdigest()


def write_object(repo: Repository, data: bytes, obj_type: ObjectType) -> str:
    """Hash, nén, ghi vào objects/<sha[:2]>/<sha[2:]> nếu chưa có."""
    sha = hash_object(data, obj_type)
    path = repo.gitdir_path("objects", sha[:2], sha[2:])

    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(zlib.compress(_encode(data, obj_type)))

    return sha


def read_object(repo: Repository, sha: str) -> tuple[ObjectType, bytes]:
    """Đọc, giải nén, tách header. Trả về (obj_type, data thô)."""
    path = repo.gitdir_path("objects", sha[:2], sha[2:])

    if not os.path.exists(path):
        raise Exception(f"Object {sha} not found in {repo.gitdir}")

    with open(path, "rb") as f:
        raw = zlib.decompress(f.read())

    header, data = raw.split(b"\0", 1)
    obj_type, _size = header.decode().split(" ", 1)

    return cast(ObjectType, obj_type), data
```

### Sáu chi tiết dễ sai

**1. `_encode` là hàm riêng, có gạch dưới.** Cùng một logic được dùng ở cả
`hash_object` lẫn `write_object`. Nếu chép đôi, một ngày nào đó bạn sẽ sửa
một chỗ và quên chỗ kia — SHA và nội dung ghi ra sẽ lệch nhau, và bug đó cực
kỳ khó tìm. Gạch dưới báo hiệu: chi tiết nội bộ, module khác đừng gọi.

**2. `\0` trong f-string là byte 0 thật.** `f"{obj_type} {len(data)}\0"` cho
ra `"blob 6\x00"`. Đây là dấu phân cách nhị phân, không phải ký tự `"0"`.

**3. `data` là `bytes`, không phải `str`.** Blob phải lưu được ảnh PNG, file
nén, mọi thứ. Đừng decode ở tầng này. Mọi hàm nhận và trả `bytes`; việc
encode/decode là chuyện của tầng gọi.

**4. `raw.split(b"\0", 1)` — đối số `1` là bắt buộc.** Nội dung file có thể
chứa byte 0 (ảnh, file nhị phân). Không giới hạn số lần cắt thì file nhị phân
sẽ bị xé vụn. Chi tiết một chữ số này là ranh giới giữa "chạy được" và "chạy
được cho tới khi ai đó commit một file PNG".

**5. `if not os.path.exists(path)` — bỏ qua nếu đã có.** SHA trùng nghĩa là
nội dung trùng, nên ghi lại cũng chỉ ra file y hệt. Bỏ qua vừa nhanh hơn vừa
tránh ghi vô ích. Hệ quả: `write_object` **idempotent** — gọi bao nhiêu lần
cũng ra cùng SHA, không lỗi. Đó không phải một cơ chế cache cài thêm, mà là
hệ quả trực tiếp của content-addressable storage.

**6. `ObjectType = Literal["blob", "tree", "commit"]`.** Không phải `str` tự
do. Type checker (và người đọc) biết ngay đây chỉ có đúng ba giá trị hợp lệ.
`cast` ở cuối `read_object` là lời hứa với type checker rằng chuỗi đọc từ đĩa
đúng là một trong ba giá trị đó.

**Lưu ý — `objects.py` không biết gì về cấu trúc bên trong của tree hay
commit.** Với nó, tất cả chỉ là `data: bytes`. Việc bytes của một tree có
dạng `<mode> <name>\0<20-byte sha>` là chuyện của [Chương 4](04-tree.md).
Ranh giới này giữ module đơn giản và dùng chung được cho cả ba loại object —
đúng như Git thật.

---

## 3.5. Hai lệnh CLI

```python
    # trong main(), phần dựng parser
    hash_object_parser = subparsers.add_parser(
        "hash-object", help="Store a file's content as a blob and print its SHA.")
    hash_object_parser.add_argument("file", help="Path to the file to store.")

    cat_file_parser = subparsers.add_parser(
        "cat-file", help="Print the decoded content of an object.")
    cat_file_parser.add_argument("-p", dest="sha", required=True, metavar="sha")
```

```python
    elif args.command == "hash-object":
        try:
            repo = Repository.find(".")
            with open(args.file, "rb") as f:
                data = f.read()
            print(objects.write_object(repo, data, "blob"))
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

    elif args.command == "cat-file":
        try:
            repo = Repository.find(".")
            _, content = objects.read_object(repo, args.sha)
            sys.stdout.buffer.write(content)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
```

Hai điểm:

- **`Repository.find(".")` là dòng đầu tiên của mọi lệnh** (trừ `init`). Đây
  sẽ là khuôn mẫu suốt các chương còn lại.
- **`sys.stdout.buffer.write(content)`, không phải `print(content)`.**
  `content` là `bytes`. `print` sẽ in ra `b'hello\n'` kèm chữ `b` và dấu nháy
  — sai. `.buffer` ghi thẳng bytes ra stdout, giữ nguyên nội dung nhị phân,
  và cho phép `tinigit cat-file -p <sha> > file.png` hoạt động đúng.

**Lưu ý — `tinigit hash-object` luôn GHI.** Git thật cần cờ `-w` mới ghi;
không có `-w` thì chỉ in SHA. `tinigit` đơn giản hoá: luôn ghi. Đây là lựa
chọn có chủ đích cho một dự án học tập, không phải thiếu sót. (Thêm cờ `-w`
là bài tập 3.4.)

---

## 3.6. Kiểm chứng

### Lớp 1 — script nháp

`demo/scratch_objects.py`:

```python
import sys
sys.path.insert(0, "src")

from tinigit.repository import Repository
from tinigit import objects

repo = Repository.init("/tmp/thu-objects")

sha = objects.write_object(repo, b"hello\n", "blob")
print("sha        :", sha)
print("mong đợi   : ce013625030ba8dba906f756967f9e9ca394464a")
print("đọc lại    :", objects.read_object(repo, sha))
print("ghi lại lần2:", objects.write_object(repo, b"hello\n", "blob"))   # cùng sha
```

```bash
rm -rf /tmp/thu-objects && python demo/scratch_objects.py
```

### Lớp 2 — đối chiếu với Git thật

Đây là bài kiểm tra thật sự của chương này.

```bash
mkdir /tmp/doi-chieu && cd /tmp/doi-chieu
git init -q            # cả hai cùng tồn tại: .git và .tinigit
tinigit init

printf 'hello\n' > a.txt

$ git hash-object a.txt
ce013625030ba8dba906f756967f9e9ca394464a
$ tinigit hash-object a.txt
ce013625030ba8dba906f756967f9e9ca394464a        # PHẢI trùng
```

Thử với file khó hơn — nhị phân, rỗng, nhiều dòng:

```bash
head -c 10000 /dev/urandom > b.bin
: > rong.txt

for f in a.txt b.bin rong.txt; do
  echo "$f: $(git hash-object $f) vs $(tinigit hash-object $f)"
done
```

Ba dòng, mỗi dòng hai SHA giống nhau. Nếu file rỗng làm bạn sai, xem lại
`len(data) == 0` đi qua `_encode` ra `"blob 0\0"` — đúng chuẩn.

Đọc ngược lại và so với Git:

```bash
$ tinigit cat-file -p ce013625030ba8dba906f756967f9e9ca394464a
hello
$ git cat-file -p ce013625030ba8dba906f756967f9e9ca394464a
hello
```

Và kiểm tra thứ hai kho object thực sự chứa gì:

```bash
$ python3 -c "
import zlib
p = '.tinigit/objects/ce/013625030ba8dba906f756967f9e9ca394464a'
print(zlib.decompress(open(p,'rb').read()))
"
b'blob 6\x00hello\n'
```

### Lớp 3 — pytest

`tests/test_ch03_objects.py`:

```python
import subprocess
import pytest
from tinigit.repository import Repository
from tinigit import objects


def test_hash_matches_known_value():
    assert objects.hash_object(b"hello\n", "blob") == \
        "ce013625030ba8dba906f756967f9e9ca394464a"


def test_hash_matches_real_git(tmp_path):
    """Đối chiếu trực tiếp với `git hash-object`."""
    f = tmp_path / "a.txt"
    f.write_bytes(b"noi dung bat ky\n")

    theirs = subprocess.run(
        ["git", "hash-object", str(f)], capture_output=True, text=True
    ).stdout.strip()

    assert objects.hash_object(f.read_bytes(), "blob") == theirs


def test_type_changes_the_sha():
    data = b"cung mot chuoi bytes"
    assert objects.hash_object(data, "blob") != objects.hash_object(data, "tree")


def test_write_then_read_roundtrip(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    sha = objects.write_object(repo, b"xin chao\n", "blob")
    assert objects.read_object(repo, sha) == ("blob", b"xin chao\n")


def test_binary_data_survives(tmp_path):
    """data chứa byte 0 — bẫy split() kinh điển."""
    repo = Repository.init(str(tmp_path / "r"))
    data = bytes(range(256)) * 4
    sha = objects.write_object(repo, data, "blob")
    assert objects.read_object(repo, sha) == ("blob", data)


def test_write_is_idempotent(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    a = objects.write_object(repo, b"same\n", "blob")
    b = objects.write_object(repo, b"same\n", "blob")
    assert a == b


def test_read_missing_object_raises(tmp_path):
    repo = Repository.init(str(tmp_path / "r"))
    with pytest.raises(Exception, match="not found"):
        objects.read_object(repo, "0" * 40)
```

`test_hash_matches_real_git` là test giá trị nhất của cả file: nó không so
với một hằng số bạn tự chép, mà so với **chính Git**.

---

## 3.7. Đối chiếu Git thật

| Điểm | Git thật | tinigit |
|---|---|---|
| Định dạng loose object | `zlib(type + " " + size + "\0" + data)` | Giống hệt |
| Mức nén | 1 (loose), cấu hình bằng `core.looseCompression` | Mặc định của Python (6) — bytes khác, SHA giống |
| Hàm băm | SHA-1 (đang chuyển dần sang SHA-256) | SHA-1 |
| `hash-object` | Cần `-w` mới ghi | Luôn ghi |
| `cat-file` | `-p` (đẹp), `-t` (loại), `-s` (kích thước), `-e` (tồn tại?) | Chỉ `-p` |
| SHA viết tắt | `git cat-file -p ce0136` chạy được | Bắt buộc đủ 40 ký tự (bài tập 3.3) |
| Packfile | Có — object cũ bị gom vào `.pack` | Chương 14 |

Muốn thấy Git làm y hệt bạn vừa làm, mở mã nguồn thật: `object-file.c`, hàm
`write_loose_object` và `hash_object_file`. Cùng một công thức, chỉ khác là
viết bằng C và lo thêm hàng chục trường hợp biên.

---

## Bài tập

**3.1 — `cat-file -t` và `-s`.** Thêm hai cờ: `-t` in ra loại object, `-s` in
ra kích thước. Cả hai đều đã nằm sẵn trong thứ `read_object` trả về (và trong
header) — gần như không cần thêm logic đọc.

**3.2 — `hash_object` không phụ thuộc repo.** Viết một test khẳng định
`hash_object` gọi được mà **không** cần bất kỳ repo nào tồn tại. Vì sao tính
chất này đáng để bảo vệ bằng test?

**3.3 — SHA viết tắt.** Cho phép `cat-file -p ce0136` (tiền tố ≥ 4 ký tự).
Gợi ý: liệt kê `objects/ce/` và tìm file bắt đầu bằng `0136`. Xử lý thế nào
nếu có **hai** object cùng khớp? (Git thật báo lỗi "ambiguous argument" — hãy
làm giống vậy.)

**3.4 — Cờ `-w`.** Làm `hash-object` giống Git thật: mặc định chỉ in SHA,
thêm `-w` mới ghi. Bạn sẽ thấy vì sao việc tách `hash_object` khỏi
`write_object` từ đầu là quyết định đúng.

**3.5 (Hiểu định dạng)** — Không chạy code, trả lời rồi mới kiểm chứng:

a) SHA của một file **rỗng** là gì? Header của nó trông ra sao?
   (Kiểm chứng: `git hash-object /dev/null`.)
b) Nếu quên `\0` mà dùng dấu cách, SHA thay đổi không? Còn `read_object` hỏng
   ở đâu?
c) Nếu ghi `f"{obj_type} {len(data)}\0"` nhưng hash trên `data` trần thì
   `write_object` và `read_object` vẫn *chạy* — hỏng ở chỗ nào, và bao giờ
   bạn mới phát hiện ra?

**3.6 (Nâng cao — `fsck`)** — Viết `tinigit fsck`: duyệt toàn bộ
`objects/`, với mỗi file thì giải nén, băm lại nội dung, so với tên file.
Báo cáo mọi object hỏng. Chưa tới 20 dòng, và nó chứng minh trực tiếp tính
chất "toàn vẹn kiểm chứng được" ở [Chương 1 mục 1.5](01-mo-hinh-object.md#15-vì-sao-lại-thiết-kế-như-vậy).

---

## Tóm tắt

- Object trên đĩa = `zlib.compress(header + data)`, với header là
  `f"{obj_type} {len(data)}\0"`.
- **SHA tính trên bản CHƯA nén**, ghi ra đĩa là bản **ĐÃ nén**. Đảo thứ tự
  này là phá vỡ content-addressable.
- Header có mặt để **phân biệt loại object**, để đọc lại biết loại, và để
  kiểm tra độ dài.
- Bytes file trên đĩa của bạn có thể **khác** Git (mức nén khác) — vẫn đúng,
  miễn SHA và bản giải nén trùng.
- `split(b"\0", 1)` — có số `1`, nếu không file nhị phân sẽ hỏng.
- `write_object` **idempotent** miễn phí, nhờ CAS.
- `objects.py` là nơi **duy nhất** biết `hashlib` và `zlib`. Chương 4 và 5
  chỉ đưa bytes vào và nhận SHA về.
- Bài kiểm tra thật sự không phải pytest, mà là `git hash-object` ra cùng một
  chuỗi.

---

[← Chương 2: Repository](02-repository.md) | [Mục lục](MUC-LUC.md) | [Chương 4: Tree →](04-tree.md)
