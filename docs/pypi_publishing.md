# Hướng dẫn Đưa Package Lên PyPI

Hiện tại, dự án `tinigit` của bạn **chưa** có mặt trên PyPI (Python Package Index). Cấu hình `pyproject.toml` hiện tại chỉ giúp bạn có thể dùng `pip` để cài đặt **từ mã nguồn trên máy tính của bạn** (local) bằng lệnh `pip install -e .`. 

Để bất kỳ ai trên thế giới cũng có thể mở terminal lên và gõ `pip install tinigit` để tải về, bạn cần phải "publish" (phát hành) mã nguồn này lên hệ thống của PyPI.

Dưới đây là các bước cần thiết để đưa package của bạn lên PyPI trong tương lai.

## Bước 1: Hoàn thiện `pyproject.toml` và `README.md`

Trước khi đưa lên mạng, bạn cần đảm bảo thông tin mô tả dự án đã đầy đủ. Những thông tin này sẽ hiển thị trên trang chủ của PyPI.
Trong `pyproject.toml`, bạn có thể thêm các thông tin như URL của Github repo, classifier (phân loại), file mô tả chi tiết:

```toml
[project]
# ... các thông tin cũ ...
readme = "README.md"
classifiers = [
    "Programming Language :: Python :: 3",
    "License :: OSI Approved :: MIT License",
    "Operating System :: OS Independent",
]

[project.urls]
Homepage = "https://github.com/dtruong46me/tini-git"
```

## Bước 2: Tạo tài khoản PyPI

Bạn cần tạo tài khoản tại 2 trang web:
1. **TestPyPI** (https://test.pypi.org/): Dùng để upload nháp, kiểm tra xem package trông như thế nào, tải thử xem có lỗi không trước khi đưa lên thật.
2. **PyPI chính thức** (https://pypi.org/): Nơi phát hành chính thức.

Bạn cũng cần vào phần Account Settings của PyPI để tạo một **API Token** (dùng làm mật khẩu để upload).

## Bước 3: Cài đặt công cụ Build và Upload

Bạn cần 2 công cụ chính là `build` (để đóng gói mã nguồn) và `twine` (để đẩy gói đó lên PyPI). Cài đặt chúng qua pip:

```bash
pip install --upgrade build twine
```

## Bước 4: Đóng gói (Build) Package

Tại thư mục gốc của dự án (nơi chứa `pyproject.toml`), chạy lệnh sau:

```bash
python -m build
```

Lệnh này sẽ tạo ra một thư mục mới tên là `dist/`. Trong đó chứa 2 file:
- File `.tar.gz` (Source Distribution - mã nguồn thô).
- File `.whl` (Wheel - gói đã được biên dịch sẵn, cài đặt nhanh hơn).

## Bước 5: Upload lên TestPyPI (Thử nghiệm)

Upload thử lên môi trường Test bằng lệnh:

```bash
python -m twine upload --repository testpypi dist/*
```
Khi được hỏi username, hãy nhập `__token__`. Password chính là mã API Token bạn đã tạo ở Bước 2.
Nếu thành công, bạn có thể thử cài đặt package từ TestPyPI bằng lệnh:
`pip install --index-url https://test.pypi.org/simple/ tinigit`

## Bước 6: Phát hành chính thức lên PyPI

Nếu bản test cài đặt tốt và hoạt động như ý, bạn có thể đẩy thẳng lên PyPI thật:

```bash
python -m twine upload dist/*
```

Chúc mừng! Từ lúc này trở đi, bất kỳ ai cũng có thể mở terminal và gõ:
```bash
pip install tinigit
```
để sử dụng công cụ của bạn.
