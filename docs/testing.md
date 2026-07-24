# Hướng dẫn Kiểm thử (Testing Guide)

Dự án sử dụng `pytest` làm framework để kiểm thử (testing). Việc kiểm thử được tự động hóa để đảm bảo các thành phần nội bộ của `tini-git` hoạt động chính xác mà không làm xáo trộn file của người dùng.

## Cài đặt thư viện test
Đảm bảo bạn đã cài đặt môi trường test bằng cách chạy:
```bash
pip install pytest
```

## Cách chạy test
Để chạy toàn bộ các tests trong dự án, đứng ở thư mục gốc (nơi chứa file `pyproject.toml`) và gõ:
```bash
pytest tests/
```

Bạn cũng có thể chạy ở chế độ chi tiết (verbose) để xem cụ thể test nào pass:
```bash
pytest -v tests/
```

## Cấu trúc của Test
Các file test được đặt trong thư mục `tests/`. Ví dụ với file `tests/test_repository.py`:
- **Sử dụng `tmp_path`**: `pytest` cung cấp một fixture (công cụ hỗ trợ) tên là `tmp_path`. Nó tự động tạo ra một thư mục ảo trống rỗng dành riêng cho mỗi test, sau đó tự động xóa đi khi test kết thúc. Chúng ta sử dụng nó để khởi tạo repo ảo nhằm tránh tạo thư mục `.tinigit` lung tung trên máy thật của bạn.
- **Assertions (`assert`)**: Logic test sử dụng lệnh `assert` để so sánh kết quả thực tế và kết quả mong muốn. Ví dụ, `assert os.path.exists(repo.gitdir)` sẽ kiểm tra xem thư mục `.tinigit` có thực sự được tạo ra hay không. Nếu không, test sẽ đánh dấu là Thất bại (Failed).

## Viết Test mới
Khi bạn phát triển chức năng mới (ví dụ lệnh `add`), bạn nên:
1. Tạo một hàm mới bắt đầu bằng chữ `test_` (ví dụ `test_add_file_to_index(tmp_path)`).
2. Viết logic giả lập người dùng gọi hàm của bạn.
3. Chạy `pytest` để xác nhận mã của bạn xử lý đúng đắn và không gây lỗi cho các logic cũ.
