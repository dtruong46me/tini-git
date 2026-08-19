# Chương 12 — Remote: push và pull giữa hai thư mục

> **Mục tiêu**: đồng bộ object và ref giữa hai kho `tinigit` trên cùng máy —
> tức là toàn bộ ý tưởng của `push`/`pull`, bỏ đi phần mạng.
>
> **Thời lượng**: ~2.5 giờ
> **Bạn sẽ viết**: `src/tinigit/remote.py`, lệnh `push` / `pull`
> **Yêu cầu trước**: [Chương 11](11-merge.md)

---

## 12.1. Câu hỏi mở đầu

`git push` nghe có vẻ là chuyện của mạng. Nhưng bóc lớp giao thức ra, nó chỉ
là hai câu hỏi:

- **Gửi những object nào?** Gửi hết thì lãng phí khủng khiếp; gửi thiếu thì
  kho bên kia hỏng.
- **Ref bên kia được cập nhật thế nào, và khi nào thì phải từ chối?**

Và câu hỏi thứ ba, quan trọng nhất về mặt khái niệm: vì sao đồng bộ giữa hai
kho lại **an toàn** đến vậy, trong khi hai bên chưa từng "nói chuyện" với
nhau trước đó?

---

## 12.2. Remote là một thư mục

```bash
tinigit push /duong/dan/toi/kho-khac
tinigit pull /duong/dan/toi/kho-khac
```

Không có `git://`, không SSH, không HTTP
([xem phạm vi khoá học](MUC-LUC.md#phạm-vi-cái-khoá-học-này-không-làm)). Bỏ
tầng mạng đi thì phần **ý tưởng** vẫn nguyên vẹn — giao thức Git thật cũng
chỉ là cách truyền đúng những gì bạn sắp viết qua một cái ống.

```
   kho A (local)                              kho B (remote)
   .tinigit/objects/  ────── chép object ────▶ .tinigit/objects/
   .tinigit/refs/     ────── cập nhật ref ───▶ .tinigit/refs/
```

---

## 12.3. Gửi những object nào

Đây là đáp án câu hỏi đầu tiên, và cũng là chỗ toàn bộ mô hình object trả
công.

```
objects_can_gui = reachable(local, local_ref) − reachable(remote, remote_ref)
```

```
reachable(repo, commit_sha):
    """Mọi object với tới được từ một commit: commit, tree, blob."""
    result = set()
    cho mỗi (sha, c) trong walk_commits(repo, commit_sha):     # Chương 9
        result.add(sha)
        result |= reachable_from_tree(repo, c["tree"])
    return result

reachable_from_tree(repo, tree_sha):
    result = {tree_sha}
    cho mỗi (mode, name, sha) trong read_tree(repo, tree_sha):
        nếu mode == "40000":  result |= reachable_from_tree(repo, sha)
        ngược lại:            result.add(sha)
    return result
```

**Vì sao phép trừ tập hợp này lại đúng và an toàn?** Vì object là
**content-addressable**: cùng SHA thì chắc chắn cùng nội dung, ở bất kỳ kho
nào, không cần thoả thuận gì trước. Bên nhận đã có `a1b2c3` thì nó có đúng
thứ mà bên gửi đang có — không thể nhầm. Đó là đáp án câu hỏi thứ ba, và là
lý do Git đồng bộ được giữa các kho chưa từng biết nhau, không cần khoá,
không cần số phiên bản, không cần đồng hồ đồng bộ.

Git thật làm y hệt, chỉ thêm một vòng đàm phán để biết bên kia đã có gì
("have"/"want") vì nó không đọc trực tiếp được kho bên kia. Ta thì đọc được —
`remote_repo = Repository.find(remote_path)` là xong.

**Lưu ý — `reachable_from_tree` cần bộ nhớ đệm.** Các commit liên tiếp dùng
chung phần lớn tree; không đệm thì bạn duyệt lại cùng những cây con hàng
nghìn lần. Một `set` các tree SHA đã duyệt là đủ.

---

## 12.4. Khi nào phải từ chối push

Đáp án câu hỏi thứ hai. Quy tắc vàng:

> Chỉ cho phép push nếu ref hiện tại của remote là **tổ tiên** của ref bạn
> đang đẩy lên (tức là fast-forward).

```
push(local, remote_path, branch):
    remote = Repository.find(remote_path)
    local_sha  = read_ref(local, "refs/heads/" + branch)
    remote_sha = read_ref(remote, "refs/heads/" + branch)      # None nếu chưa có

    nếu remote_sha và KHÔNG is_ancestor(local, remote_sha, local_sha):
        raise "Updates were rejected because the remote contains work
               that you do not have locally."

    cho mỗi sha trong reachable(local, local_sha) − reachable(remote, remote_sha):
        chép object từ local sang remote

    write_ref(remote, "refs/heads/" + branch, local_sha)       # ref sau cùng
```

Vì sao phải từ chối? Vì ghi đè ref của remote sẽ làm các commit chỉ có ở
remote thành **mồ côi** — công việc của người khác biến mất khỏi mọi nhánh.
Đây chính là thông báo `! [rejected] ... (fetch first)` mà bạn gặp hằng ngày.
`--force` bỏ qua kiểm tra này, và đó là lý do nó nguy hiểm.

`is_ancestor` là bài tập 9.6 — lại một hàm nữa được dùng lại.

**Lưu ý — thứ tự bắt buộc: chép object TRƯỚC, cập nhật ref SAU.** Nếu làm
ngược lại và tiến trình chết giữa chừng, ref của remote sẽ trỏ tới một commit
mà object của nó chưa tới nơi — kho hỏng, mọi lệnh đọc đều lỗi. Ngược lại,
nếu chép object xong rồi mới chết trước khi ghi ref, hậu quả chỉ là vài object
mồ côi vô hại (và [`gc`](13-gc.md) sẽ dọn). **Luôn để bước không thể quay lui
ở cuối cùng.**

---

## 12.5. Pull

Pull là push theo chiều ngược lại, cộng thêm một bước hoà giải:

```
pull(local, remote_path, branch):
    1. chép object từ remote về local (chiều ngược lại của push)
    2. remote_sha = read_ref(remote, "refs/heads/" + branch)
    3. nếu local chưa có nhánh đó:      write_ref và checkout
    4. nếu local_sha là tổ tiên:        FAST-FORWARD (dời ref + khôi phục worktree)
    5. ngược lại:                       merge(remote_sha)      ← Chương 11
```

Bước 5 làm rõ một điều mà nhiều người dùng Git lâu năm vẫn mơ hồ:
**`pull` = `fetch` + `merge`**. Nó không phải một phép màu riêng; nó là hai
thứ bạn đã viết xong ghép lại. Cũng vì thế `git pull --rebase` mới tồn tại —
chỉ là thay bước 5 bằng một cách hoà giải khác.

**Lưu ý — hãy tách `fetch` thành hàm riêng ngay từ đầu.** Bước 1–2 là
`fetch`; bước 3–5 là hoà giải. Tách ra thì bạn có luôn lệnh `tinigit fetch`
miễn phí, và test được từng nửa.

Git thật còn lưu ref của remote riêng ở `refs/remotes/origin/<nhánh>` để phân
biệt "nhánh của tôi" với "nhánh của họ, lần cuối tôi thấy". Đó là bài tập
12.5, và là lý do khuyến nghị dùng đường dẫn ref đầy đủ từ
[Chương 6](06-head-va-refs.md#63-thiết-kế-refspy).

---

## 12.6. Kiểm chứng

```bash
mkdir /tmp/kho-a && cd /tmp/kho-a && tinigit init
printf 'a\n' > a.txt && tinigit commit -m "first"

mkdir /tmp/kho-b && cd /tmp/kho-b && tinigit init

cd /tmp/kho-a
$ tinigit push /tmp/kho-b
Enumerating objects: 3, done.
To /tmp/kho-b
 * [new branch]  master -> master

$ cd /tmp/kho-b && tinigit log | head -1
commit a1b2c3...                      # commit đã sang tới nơi

$ find .tinigit/objects -type f | wc -l
3                                      # commit + tree + blob, không thừa
```

Kiểm tra phép trừ tập hợp thật sự có tác dụng:

```bash
cd /tmp/kho-a
printf 'b\n' > b.txt && tinigit commit -m "second"

$ tinigit push /tmp/kho-b
Enumerating objects: 3, done.          # chỉ commit + tree + blob MỚI
                                       # blob "a\n" cũ KHÔNG được gửi lại
```

Kiểm tra từ chối non-fast-forward:

```bash
cd /tmp/kho-b && printf 'khac\n' > c.txt && tinigit commit -m "cua B"
cd /tmp/kho-a && printf 'khac\n' > d.txt && tinigit commit -m "cua A"

$ tinigit push /tmp/kho-b
Error: Updates were rejected because the remote contains work that you do
not have locally. Pull first.

$ tinigit pull /tmp/kho-b
Merge made by the 3-way strategy.
$ tinigit push /tmp/kho-b              # giờ mới được
```

`tests/test_ch12_remote.py` nên phủ: (1) push lần đầu tạo nhánh ở remote,
(2) push lần hai chỉ gửi object mới, (3) push non-fast-forward bị từ chối,
(4) pull fast-forward, (5) pull cần merge, (6) object ở remote sau push đủ để
`read_object` mọi thứ với tới được — tức kho không hỏng.

Test (6) là quan trọng nhất và dễ bị bỏ sót: một push gửi thiếu object vẫn
"thành công" cho tới khi ai đó checkout và gặp `Object ... not found`.

---

## 12.7. Đối chiếu Git thật

| Điểm | Git thật | tinigit |
|---|---|---|
| Vận chuyển | `git://`, SSH, HTTPS, local | Chỉ đường dẫn local |
| Đàm phán | `have`/`want` qua giao thức | Đọc thẳng kho bên kia |
| Dạng dữ liệu | Packfile (Chương 14) | Chép từng loose object |
| Ref theo dõi | `refs/remotes/origin/*` | Bài tập 12.5 |
| Cấu hình remote | `.git/config` (`origin`, refspec) | Truyền đường dẫn mỗi lần |
| Từ chối non-FF | Có, `--force` / `--force-with-lease` để ép | Có (bài tập 12.4 cho `--force`) |
| Nguyên tử | Cập nhật ref qua khoá file | Ghi thẳng |

---

## Bài tập

**12.1 — `reachable(repo, sha)`** có bộ nhớ đệm cho tree.

**12.2 — `push`** với đầy đủ kiểm tra fast-forward, chép object **trước**,
ghi ref **sau**.

**12.3 — `fetch` và `pull`.** Tách hai hàm; `pull` gọi merge của Chương 11
khi cần.

**12.4 — `--force`.** Cho phép ép push, in cảnh báo rõ ràng về những commit
sẽ thành mồ côi ở remote (đếm được bằng phép trừ tập hợp).

**12.5 — Ref theo dõi.** Lưu `refs/remotes/origin/<nhánh>` sau mỗi fetch. Rồi
thêm `tinigit status` hiển thị `Your branch is ahead of 'origin/master' by 2
commits.` — con số đó tính bằng `walk_commits` + phép trừ tập hợp.

**12.6 (Hiểu mô hình)** — Không chạy code: kho A và kho B cùng có commit
`a1b2c3`, nhưng hai người tạo ra nó độc lập trên hai máy khác nhau (cùng nội
dung, cùng metadata). Chuyện gì xảy ra khi push? Có xung đột không? Vì sao?

**12.7 (Nâng cao — hỏng giữa chừng)** — Viết một test mô phỏng: chép được một
nửa số object rồi ném exception. Kiểm tra rằng ref của remote **không** bị
cập nhật, và kho remote vẫn đọc được bình thường.

---

## Tóm tắt

- Remote trong khoá học là **một thư mục**; bỏ tầng mạng không làm mất ý
  tưởng nào.
- Cần gửi = `reachable(local, ref_mới)` **trừ** `reachable(remote, ref_cũ)`.
- Phép trừ đó đúng vì object là **content-addressable** — cùng SHA thì chắc
  chắn cùng nội dung, không cần thoả thuận trước. Đây là lý do Git đồng bộ an
  toàn giữa các kho lạ.
- **Chép object trước, ghi ref sau.** Đảo lại là làm hỏng kho bên kia khi có
  sự cố.
- Từ chối push non-fast-forward, vì ghi đè ref biến công việc của người khác
  thành mồ côi.
- **`pull` = `fetch` + `merge`.** Không có gì hơn.

---

[← Chương 11: Merge](11-merge.md) | [Mục lục](MUC-LUC.md) | [Chương 13: Garbage collection →](13-gc.md)
