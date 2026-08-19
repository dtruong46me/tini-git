# Chương 1 — Mô hình object: bốn thứ, không hơn

> **Mục tiêu**: hiểu Git *thật sự* lưu cái gì xuống đĩa, bằng cách mổ xẻ một
> thư mục `.git` thật — trước khi tự viết lại nó.
>
> **Thời lượng**: ~1.5 giờ
> **Bạn sẽ viết**: không dòng code nào. Chỉ gõ lệnh và nhìn.
> **Yêu cầu trước**: [Chương 0](00-bat-dau.md)

---

## 1.1. Câu hỏi mở đầu

Bạn gõ dòng này mỗi ngày:

```bash
git commit -m "fix bug"
```

Và bạn biết nó "lưu lại thay đổi". Nhưng hãy hỏi kỹ hơn:

- Commit lưu **thay đổi** (diff), hay lưu **toàn bộ ảnh chụp** dự án?
- Nếu là ảnh chụp toàn bộ, vì sao repo 5000 commit không nặng 5000 lần dự án?
- Vì sao `git checkout` một nhánh khác của repo 1GB chỉ mất một giây?
- Vì sao đổi message của một commit cũ lại làm **mọi** commit sau nó đổi SHA?
- `HEAD detached at 3f4a1c2` thực chất là trạng thái gì?

Năm câu hỏi này có chung một câu trả lời: **mô hình object**. Và đó là toàn
bộ nội dung chương này.

---

## 1.2. Trực giác: Git là một key-value store

Đây là hiểu lầm phổ biến nhất: *"Git lưu các bản diff, rồi cộng dồn lại"*.

Không. Git là một **kho key-value** cực kỳ đơn giản:

```
                    ┌──────────────────────────┐
   nội dung  ──────▶│   Git object store       │──────▶  SHA-1 (khoá)
   (bytes)          │  bạn đưa bytes vào,      │
                    │  nhận về một mã 40 ký tự │
   SHA-1  ─────────▶│  đưa mã vào,             │──────▶  nội dung (bytes)
                    │  nhận về bytes           │
                    └──────────────────────────┘
```

Khoá **không phải** do bạn đặt. Khoá **chính là** hash của nội dung. Đây gọi
là **content-addressable storage (CAS)** — địa chỉ *là* nội dung, băm ra.

Trên đĩa, kho đó chỉ là một cây thư mục:

```
.git/objects/ce/013625030ba8dba906f756967f9e9ca394464a
             ▲▲ ▲
             ││ └── 38 ký tự hex còn lại  = tên file
             └┴──── 2 ký tự hex đầu       = tên thư mục
```

Tách 2/38 chỉ để tránh một thư mục chứa hàng triệu file phẳng — hệ thống file
sẽ ì ạch. Không ảnh hưởng gì tới cách tính SHA.

Toàn bộ Git được xây trên kho này, cộng thêm **vài file văn bản chứa con
trỏ**. Hết. Không có cơ sở dữ liệu, không có state ẩn nào khác.

---

## 1.3. Bốn nguyên thuỷ

Kho object chứa đúng ba loại object, cộng với một loại con trỏ nằm ngoài kho:

| Nguyên thuỷ | Là gì | Nằm ở đâu | Bất biến? |
|---|---|---|---|
| **blob** | Nội dung một file. Chỉ bytes. | `.git/objects/` | Có |
| **tree** | Một thư mục: danh sách `(mode, tên, sha)` | `.git/objects/` | Có |
| **commit** | Một tree + parent + tác giả + message | `.git/objects/` | Có |
| **ref / HEAD** | Một file văn bản chứa SHA hoặc tên nhánh | `.git/refs/`, `.git/HEAD` | **Không** |

Ba cái đầu **bất biến**: một SHA vĩnh viễn có nghĩa là đúng một nội dung đó.
Cái thứ tư **thay đổi được** — và đó chính là thứ làm nên "lịch sử di
chuyển": nhánh tiến lên, HEAD chuyển chỗ.

Ghi nhớ bảng này. Mười bốn chương còn lại của khoá học chỉ là các cách khác
nhau để **tạo**, **đi theo**, hoặc **trỏ lại** vào bốn dòng đó.

### blob — nội dung, không tên

Một blob **không biết tên file của nó**. Không biết đường dẫn, không biết
quyền truy cập, không biết thời điểm sửa. Nó chỉ là bytes.

Hệ quả trực tiếp và rất đẹp: hai file khác tên nhưng **cùng nội dung** hash
ra cùng SHA, nên chỉ tốn **một** object trên đĩa. Bạn copy một file 10MB
thành 50 bản ở 50 thư mục khác nhau — Git vẫn chỉ lưu một lần. Dedupe không
phải một tính năng được cài thêm; nó **rơi ra** từ việc dùng hash làm địa chỉ.

Vậy tên file nằm ở đâu? Ở tầng trên: trong tree.

### tree — một thư mục

Một tree object là danh sách các mục, mỗi mục một dòng logic:

```
<mode> <tên>  ->  <sha của một blob (file) hoặc một tree khác (thư mục con)>
```

Tree **đệ quy**: tree gốc trỏ tới blob cho các file và tới tree khác cho thư
mục con, xuống tới tận cùng. Một SHA của tree gốc là đủ để mô tả **toàn bộ**
trạng thái thư mục làm việc tại một thời điểm.

### commit — ảnh chụp gắn vào lịch sử

```
tree   <sha>       ← ảnh chụp TOÀN BỘ dự án tại thời điểm này
parent <sha>       ← commit trước đó (không có ở commit đầu tiên)
author ...
committer ...

<message>
```

Chú ý dòng đầu: `tree`, **không phải** `diff`. Mỗi commit trỏ tới một ảnh
chụp **đầy đủ**, không phải một tập thay đổi.

> **Vậy sao repo không phình to?** Vì các ảnh chụp **dùng chung object**. Sửa
> 1 file trong dự án 1000 file: commit mới cần 1 blob mới, vài tree mới trên
> đường từ gốc xuống file đó, và 1 commit mới. 999 blob còn lại được **trỏ
> lại** đúng những object cũ — cùng nội dung thì cùng SHA thì cùng object.
> (Chương 14 sẽ thêm một tầng nén nữa: packfile.)

Vì mỗi commit ghi SHA của cha nó, các commit tạo thành một **chuỗi** — và
khi có nhánh/merge thì thành đồ thị có hướng không chu trình (DAG). Đi ngược
chuỗi `parent` từ một commit bất kỳ *chính là* `git log` (Chương 9).

Đây cũng là lời giải cho câu hỏi thứ tư ở mục 1.1: SHA của commit được tính
trên toàn bộ nội dung của nó, **bao gồm cả dòng `parent`**. Sửa một commit cũ
→ SHA nó đổi → dòng `parent` của commit sau đổi → SHA commit sau đổi → domino
đổ tới tận HEAD. Lịch sử Git không "khó sửa" vì có cơ chế bảo vệ; nó khó sửa
vì **toán học**.

### ref và HEAD — con trỏ có tên

Object bất biến, nên phải có thứ gì đó **thay đổi được** để trỏ vào "commit
mới nhất của nhánh". Đó là **ref**: một file văn bản chứa một SHA.

```
.git/refs/heads/main   -->  nội dung: dfa3c441a2aad81b3f04ce0411aa63603ce9eb91
```

Đọc kỹ: **một nhánh là một file chứa 40 ký tự**. Không hơn.

- Tạo nhánh = tạo một file. Nên nó tức thời, kể cả với repo khổng lồ.
- Commit trên nhánh = ghi đè file đó bằng SHA mới.
- Xoá nhánh = xoá file. (Các commit vẫn còn trong kho object — xem Chương 13.)

**HEAD** trả lời câu "tôi đang đứng ở đâu". Là file `.git/HEAD`, ở đúng một
trong hai dạng:

```
ref: refs/heads/main     # bình thường: HEAD trỏ tới NHÁNH, nhánh trỏ tới commit
dfa3c441...              # detached: HEAD trỏ THẲNG tới một commit
```

Và đây là lời giải cho câu hỏi thứ năm: "detached HEAD" nghĩa là file `HEAD`
đang chứa SHA thay vì chứa `ref: ...`. Bạn vẫn xem được code, vẫn commit được
— nhưng vì không có nhánh nào trỏ tới commit mới, khi bạn `checkout` đi chỗ
khác thì không còn cái tên nào dẫn về nó nữa. Không có gì bí ẩn; chỉ là một
file văn bản đang ở dạng thứ hai.

---

## 1.4. Lab: mổ xẻ một `.git` thật

Lý thuyết đủ rồi. Gõ theo từng dòng dưới đây — đây là phần quan trọng nhất
của chương.

```bash
mkdir /tmp/lab && cd /tmp/lab
git init -q
git config user.name  "Alice"
git config user.email "alice@example.com"

printf 'hello\n' > hello.txt
mkdir src && printf 'print("hi")\n' > src/app.py

git add -A
git commit -qm "first commit"
```

Một commit, hai file. Xem kho object có gì:

```bash
$ find .git/objects -type f | sort
.git/objects/21/2c4fdae26c1d9b9ecee80ce328176151064663
.git/objects/45/2af30b17e3031f77b6c3f06b0d123c7c28be54
.git/objects/b8/0e3222ab264bd7cafb376749bd18814fd66776
.git/objects/ce/013625030ba8dba906f756967f9e9ca394464a
.git/objects/df/a3c441a2aad81b3f04ce0411aa63603ce9eb91
```

**Năm** object cho **hai** file. (Đây là đáp án bài tập 0.3.) Hỏi từng cái là
gì — `git cat-file -t` cho biết loại:

```bash
$ for o in $(find .git/objects -type f | sed 's|.*objects/||; s|/||'); do
    echo "$o  $(git cat-file -t $o)"
  done
212c4fda...  tree      ← thư mục src/
452af30b...  tree      ← thư mục gốc
b80e3222...  blob      ← nội dung src/app.py
ce013625...  blob      ← nội dung hello.txt
dfa3c441...  commit    ← commit
```

Hai blob (một cho mỗi file), hai tree (một cho thư mục gốc, một cho `src/`),
một commit. Đúng bằng mô hình ở mục 1.3.

### Đi từ HEAD xuống đáy

```bash
$ cat .git/HEAD
ref: refs/heads/main

$ cat .git/refs/heads/main
dfa3c441a2aad81b3f04ce0411aa63603ce9eb91
```

HEAD → nhánh `main` → commit `dfa3c441`. Mở commit đó ra:

```bash
$ git cat-file -p dfa3c441
tree 452af30b17e3031f77b6c3f06b0d123c7c28be54
author Alice <alice@example.com> 1700000000 +0700
committer Alice <alice@example.com> 1700000000 +0700

first commit
```

Không có `parent` — đây là commit đầu tiên. Đi tiếp xuống tree gốc:

```bash
$ git cat-file -p 452af30b
100644 blob ce013625030ba8dba906f756967f9e9ca394464a    hello.txt
040000 tree 212c4fdae26c1d9b9ecee80ce328176151064663    src
```

Một file, một thư mục con. Đi tiếp:

```bash
$ git cat-file -p 212c4fda
100644 blob b80e3222ab264bd7cafb376749bd18814fd66776    app.py

$ git cat-file -p b80e3222
print("hi")
```

Bạn vừa đi hết con đường:

```
HEAD ──▶ refs/heads/main ──▶ commit dfa3c441
                                  │ tree
                                  ▼
                             tree 452af30b  (thư mục gốc)
                                  ├── hello.txt ──▶ blob ce013625  "hello\n"
                                  └── src      ──▶ tree 212c4fda
                                                       └── app.py ──▶ blob b80e3222
```

**Đây là toàn bộ Git.** Mọi lệnh bạn từng gõ chỉ là một cách đi trên sơ đồ
này, hoặc một cách viết thêm node vào nó.

### Kiểm chứng: SHA đúng là hash của nội dung

```bash
$ git hash-object hello.txt
ce013625030ba8dba906f756967f9e9ca394464a
```

Trùng đúng tên object ở trên. Không phải trùng hợp — nó **là** định nghĩa.

Chi tiết quan trọng, sẽ quay lại rất kỹ ở [Chương 3](03-blob-va-kho-object.md):
SHA **không** được tính trên `"hello\n"` trần, mà trên một **header** ghép
vào trước:

```bash
$ printf 'blob 6\0hello\n' | sha1sum
ce013625030ba8dba906f756967f9e9ca394464a
```

`"blob 6\0"` + `"hello\n"`. Hãy tự chạy hai dòng trên và nhìn hai chuỗi trùng
nhau — khoảnh khắc đó đáng giá hơn cả chương này.

### File trên đĩa thì bị nén

```bash
$ cat .git/objects/ce/013625030ba8dba906f756967f9e9ca394464a
xKÊÉÏHÍÉÉ×             # rác nhị phân

$ python -c "
import zlib
print(zlib.decompress(open('.git/objects/ce/013625030ba8dba906f756967f9e9ca394464a','rb').read()))
"
b'blob 6\x00hello\n'
```

Object trên đĩa = `zlib.compress(header + nội_dung)`. Còn SHA thì tính trên
bản **chưa nén**. Thứ tự này quan trọng và là lỗi kinh điển của người mới —
[Chương 3](03-blob-va-kho-object.md) sẽ mổ xẻ.

### Thí nghiệm dedupe

```bash
$ cp hello.txt xin-chao.txt
$ git hash-object xin-chao.txt
ce013625030ba8dba906f756967f9e9ca394464a     # y hệt!
```

Khác tên, cùng nội dung → cùng object. Tên file sẽ được ghi ở tree, không
phải ở blob.

### Xem bytes thô của một tree

`git cat-file -p` in ra bản đã "làm đẹp". Bản thật thì như sau:

```bash
$ git cat-file tree 452af30b | xxd
00000000: 3130 3036 3434 2068 656c 6c6f 2e74 7874  100644 hello.txt
00000010: 00ce 0136 2503 0ba8 dba9 06f7 5696 7f9e  ...6%.......V...
00000020: 9ca3 9446 4a34 3030 3030 2073 7263 0021  ...FJ40000 src.!
00000030: 2c4f dae2 6c1d 9b9e cee8 0ce3 2817 6151  ,O..l.......(.aQ
00000040: 0646 63                                  .Fc
```

Đọc ra: `100644 hello.txt\0` + **20 byte SHA thô** + `40000 src\0` + 20 byte
SHA thô. Ba điều bất ngờ ở đây, cả ba sẽ hành bạn ở [Chương 4](04-tree.md)
nếu không để ý:

- SHA trong tree là **20 byte nhị phân**, không phải 40 ký tự hex.
- Mode của thư mục là `40000`, **không** phải `040000` như `-p` hiển thị.
- Không có dấu phân cách giữa các mục — mục sau bắt đầu ngay sau 20 byte SHA
  của mục trước.

---

## 1.5. Vì sao lại thiết kế như vậy

Ba tính chất rơi ra "miễn phí" từ việc dùng hash nội dung làm địa chỉ:

| Tính chất | Vì sao có |
|---|---|
| **Dedupe tự động** | Cùng nội dung → cùng SHA → cùng một file trên đĩa. Không cần bảng tra, không cần so sánh. |
| **Toàn vẹn kiểm chứng được** | Băm lại nội dung đọc lên, so với tên file. Lệch nghĩa là đĩa hỏng. `git fsck` chỉ làm đúng thế. |
| **So sánh cây cực nhanh** | Hai thư mục giống nhau ⟺ hai tree cùng SHA. So **một** chuỗi 40 ký tự thay vì duyệt hàng nghìn file. Đây là lý do `git status` và `git diff` nhanh (Chương 10). |

Và một hệ quả nữa, ít được nói tới: vì object bất biến, **mọi thao tác "sửa
lịch sử" thực chất là tạo object mới**. `git commit --amend` không sửa commit
cũ — nó viết một commit mới rồi dời ref. Commit cũ vẫn nằm đó cho tới khi bị
gom rác (Chương 13). Đó là lý do bạn hầu như luôn cứu lại được thứ tưởng đã
mất.

---

## 1.6. Cái Git có mà `tinigit` bỏ qua

Để bạn không hoang mang khi thấy `.git` thật có nhiều thứ hơn `.tinigit`:

| Trong `.git` thật | `tinigit` có? | Vì sao |
|---|---|---|
| `objects/` (loose) | Có (Ch.3) | Trung tâm của khoá học |
| `refs/heads/` | Có (Ch.6–7) | Trung tâm của khoá học |
| `HEAD` | Có (Ch.6) | Trung tâm của khoá học |
| `index` (staging area) | **Không** | Ta commit thẳng từ thư mục làm việc. Staging là tiện ích cho người dùng, không phải một phần của mô hình object. |
| `objects/pack/` | Ch.14, muộn | Chỉ là tối ưu lưu trữ. Loose object đủ để hiểu mọi thứ. |
| `logs/` (reflog) | **Không** | Nhật ký tiện ích. |
| `config`, `hooks/`, `info/` | **Không** | Không dạy thêm gì về mô hình object. |

Nếu về sau bạn muốn viết `tinigit add` với staging area thật, mọi thứ trong
Chương 3–5 vẫn dùng lại được nguyên vẹn — index chỉ là một file phụ nằm bên
cạnh, không phải một mô hình khác.

---

## Bài tập

**1.1 (Dò ngược bằng tay)** — Trong repo lab ở trên, sửa `hello.txt` thành
`hello world`, `git add -A && git commit -m "second"`. Rồi:

a) Có bao nhiêu object mới được tạo? Hãy **đoán trước**, rồi đếm bằng `find`.
b) Blob của `src/app.py` có bị tạo lại không? Vì sao?
c) Tree của `src/` có SHA đổi không? Còn tree gốc?

**1.2 (Commit thứ hai)** — `git cat-file -p HEAD` của commit thứ hai. Nó khác
commit đầu ở dòng nào? Dòng `parent` chứa SHA của cái gì?

**1.3 (Tự tính SHA)** — Không dùng `git hash-object`, hãy tính SHA của một
file chứa đúng chuỗi `tini-git\n` bằng Python:

```python
import hashlib
data = b"tini-git\n"
# header = ?
# print(hashlib.sha1(...).hexdigest())
```

Rồi kiểm chứng bằng `git hash-object`. Làm được bài này là bạn đã viết xong
một nửa Chương 3.

**1.4 (Nhánh chỉ là file)** — Chạy `git branch thu-nghiem`, rồi:

```bash
cat .git/refs/heads/thu-nghiem
cat .git/refs/heads/main
```

Hai file này khác nhau chỗ nào? Bây giờ thử `echo <sha-commit-dau> >
.git/refs/heads/thu-nghiem` rồi `git log thu-nghiem`. Bạn vừa "reset" một
nhánh bằng `echo`.

**1.5 (Nâng cao — detached HEAD bằng tay)** — Ghi thẳng SHA của commit đầu
tiên vào `.git/HEAD` (thay cho dòng `ref: ...`), rồi chạy `git status`. Git
nói gì? Khôi phục lại bằng cách ghi lại `ref: refs/heads/main`.

---

## Tóm tắt

- Git = **một kho key-value content-addressable** + **vài file văn bản chứa
  con trỏ**. Không có gì khác.
- Bốn nguyên thuỷ: **blob** (nội dung), **tree** (thư mục), **commit** (ảnh
  chụp + cha + metadata), **ref/HEAD** (con trỏ đổi được).
- Commit lưu **ảnh chụp đầy đủ**, không lưu diff. Không phình to vì các ảnh
  chụp dùng chung object.
- Địa chỉ của object = **SHA-1 của `header + nội dung`**, tính trên bản
  **chưa nén**; trên đĩa thì lưu bản **đã nén** zlib.
- Object **bất biến**; chỉ ref và HEAD thay đổi. Sửa lịch sử = tạo object mới
  rồi dời con trỏ.
- Một **nhánh** là một file 41 byte. Một **detached HEAD** là file `HEAD` ở
  dạng chứa SHA thay vì chứa `ref:`.
- Trong tree, SHA nằm ở dạng **20 byte thô**, mode thư mục là `40000`. Nhớ
  kỹ, Chương 4 sẽ hỏi lại.

---

[← Chương 0: Bắt đầu](00-bat-dau.md) | [Mục lục](MUC-LUC.md) | [Chương 2: Repository →](02-repository.md)
