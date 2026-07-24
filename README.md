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

Bạn có thể thắc mắc làm sao gói Python này có thể cài đặt được lệnh `tinigit` để gọi trực tiếp trên terminal. Bí quyết nằm ở file `pyproject.toml` và module `argparse` của Python:

1. **Trong `pyproject.toml`**: 
   Chúng ta khai báo một entry-point (điểm bắt đầu) cho package tại mục `[project.scripts]`:
   ```toml
   [project.scripts]
   tinigit = "tini_git.cli:main"
   ```
   Điều này nói với `pip` rằng: "Khi cài đặt gói này, hãy tạo một executable (file thực thi) tên là `tinigit` và khi người dùng gõ lệnh này, hãy chạy hàm `main()` nằm trong file `src/tini_git/cli.py`".

2. **Trong `src/tini_git/cli.py`**:
   Hàm `main()` sử dụng thư viện `argparse` để phân tích (parse) các đối số truyền vào từ terminal (ví dụ lệnh `init`). Nó gọi trực tiếp các tính năng core trong `repository.py` để xử lý logic.

## Tài liệu chi tiết

Vui lòng tham khảo thư mục `docs/` để biết thêm chi tiết về kế hoạch phát triển và hướng dẫn kiểm thử.
- [Kế hoạch & Các giai đoạn phát triển](docs/plan.md)
- [Hướng dẫn Testing](docs/testing.md)