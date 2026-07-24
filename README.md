# tini-git

A tiny, educational Git implementation from scratch in Python. The goal of this project is to build a minimal version of version control system similar to Git to understand its internal data structures and mechanics.

## Installation

This project is configured as a standard Python package using `pyproject.toml`. 

To install the package in "editable" mode for development:
```bash
pip install -e .
```

Sau khi cài đặt, bạn có thể sử dụng câu lệnh CLI `tinigit` ở bất kỳ đâu trong terminal của bạn.

## Cấu trúc Câu lệnh CLI (`tinigit`) hoạt động như thế nào?

Bạn có thể thắc mắc làm sao gói Python này có thể cài đặt được lệnh `tinigit` để gọi trực tiếp trên terminal. Bí quyết nằm ở file `pyproject.toml` qua cơ chế **entry-points** của Python.

1. **Cấu hình trong `pyproject.toml`**: 
   Chúng ta khai báo lệnh CLI tại mục `[project.scripts]`:
   ```toml
   [project.scripts]
   tinigit = "tinigit.cli:main"
   ```
   Cú pháp này có nghĩa là: 
   - `tinigit` (bên trái dấu `=`): Tên của lệnh (executable) sẽ được tạo ra trên hệ thống.
   - `"tinigit.cli:main"` (bên phải): Khi gõ lệnh trên, Python sẽ tìm module `tinigit.cli` và thực thi hàm `main()`.

2. **Cách thử nghiệm thay đổi tên lệnh**:
   Để hiểu rõ hơn, bạn có thể thử tự đổi tên lệnh này thành một tên khác (ví dụ: `mygit`) và xem kết quả.

   **Bước 1:** Mở file `pyproject.toml` và sửa phần `[project.scripts]` thành:
   ```toml
   [project.scripts]
   mygit = "tinigit.cli:main"
   ```
   **Bước 2:** Cài đặt lại package để hệ thống cập nhật lệnh mới (chạy lệnh này trong terminal, tại thư mục gốc của dự án):
   ```bash
   pip install -e .
   ```
   **Bước 3:** Chạy thử lệnh mới! Bây giờ lệnh `tinigit` cũ có thể đã bị thay thế, bạn hãy gõ:
   ```bash
   mygit --help
   ```
   Bạn sẽ thấy lệnh `mygit` hoạt động y hệt như `tinigit` trước đó vì nó trỏ đến cùng một hàm `main()`!

   *(Sau khi thử nghiệm xong, bạn nhớ đổi lại thành `tinigit = "tinigit.cli:main"` và chạy lại `pip install -e .` nhé).*

## Tài liệu chi tiết

Vui lòng tham khảo thư mục `docs/` để biết thêm chi tiết về kế hoạch phát triển và hướng dẫn kiểm thử.
- [Kế hoạch & Các giai đoạn phát triển](docs/plan.md)
- [Hướng dẫn Testing](docs/testing.md)