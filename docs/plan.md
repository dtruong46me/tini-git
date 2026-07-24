# Kế hoạch phát triển Tini-Git

Danh sách các tính năng và thành phần cốt lõi cần phát triển cho dự án `tini-git`.

- [x] **Phase 1: Filesystem, CLI, Repository**
  - Chức năng: Khởi tạo repository (`tinigit init`), xử lý CLI cơ bản.
  
- [ ] **Phase 2: Hash Object & Blob**
  - Chức năng: Băm nội dung file (SHA-1) và lưu trữ dưới dạng blob. Nén dữ liệu với `zlib`.
  - Lệnh: `tinigit hash-object <file>`, `tinigit cat-file -p <sha>`.

- [ ] **Phase 3: Tree**
  - Chức năng: Tạo đối tượng Tree để lưu trữ cấu trúc thư mục (snapshot).
  - Lệnh: `tinigit write-tree`, `tinigit ls-tree <sha>`.

- [ ] **Phase 4: Commit**
  - Chức năng: Tạo đối tượng Commit liên kết tới Tree và Commit cha, lưu trữ metadata (author, message).
  - Lệnh: `tinigit commit -m "message"`.

- [ ] **Phase 5: HEAD**
  - Chức năng: Quản lý con trỏ `HEAD` (trỏ tới branch hiện tại).

- [ ] **Phase 6: Branch**
  - Chức năng: Tạo và xóa các nhánh (branch) đơn giản.
  - Lệnh: `tinigit branch <tên>`, `tinigit branch -d <tên>`.

- [ ] **Phase 7: Checkout**
  - Chức năng: Khôi phục working directory từ một snapshot và cập nhật HEAD.
  - Lệnh: `tinigit checkout <branch|sha>`.

- [ ] **Phase 8: Log**
  - Chức năng: Hiển thị lịch sử commit.
  - Lệnh: `tinigit log`.

- [ ] **Phase 9: Diff**
  - Chức năng: So sánh sự thay đổi giữa 2 snapshot.
  - Lệnh: `tinigit diff <sha1> <sha2>`.

- [ ] **Phase 10: Merge**
  - Chức năng: Gộp 2 nhánh (Three-way merge), phát hiện xung đột (conflict).
  - Lệnh: `tinigit merge <branch>`.

- [ ] **Phase 11: Remote (push/pull)**
  - Chức năng: Giao tiếp với một repo khác (mô phỏng remote), đồng bộ reference.
  - Lệnh: `tinigit push <remote>`, `tinigit pull <remote>`.

- [ ] **Phase 12: Garbage Collection (GC)**
  - Chức năng: Dọn dẹp các đối tượng không còn được tham chiếu.
  - Lệnh: `tinigit gc`.

- [ ] **Phase 13: Packfile**
  - Chức năng: Nén các đối tượng rời rạc vào chung một file để tối ưu lưu trữ.

- [ ] **Phase 14: Performance Optimization**
  - Chức năng: Tối ưu I/O, cache, cấu trúc index.