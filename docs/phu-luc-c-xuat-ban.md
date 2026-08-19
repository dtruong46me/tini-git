# Phụ lục C — Xuất bản lên PyPI

> Không thuộc nội dung khoá học, nhưng cần khi bạn muốn người khác
> `pip install tinigit` được. Quy trình một lần + các lần phát hành sau.

---

## C.1. Hiện trạng

`tinigit` **chưa** được xuất bản trên PyPI. Hiện tại `pyproject.toml` chỉ cho
phép cài **từ mã nguồn trên máy mình** bằng `pip install -e .`
([Chương 0](00-bat-dau.md#04-pyprojecttoml)). Muốn ai cũng cài được thì phải
build rồi upload.

---

## C.2. Metadata

`pyproject.toml` đã khai báo `readme`, `classifiers`, `[project.urls]` cho
trang PyPI. Thứ duy nhất còn là placeholder:

```toml
[project]
authors = [
    { name = "Your Name", email = "your.email@example.com" },  # TODO
]
```

Điền trước lần phát hành đầu tiên — PyPI hiển thị thông tin này trên trang
dự án và **không sửa được** sau khi một phiên bản đã upload.

---

## C.3. Tài khoản

Cần tài khoản ở cả hai nơi:

- **TestPyPI** (https://test.pypi.org/) — chạy thử, xem trang hiển thị ra sao
  và kiểm tra việc cài đặt trước khi công khai.
- **PyPI** (https://pypi.org/) — nơi thật.

Trong *Account Settings* của mỗi tài khoản, tạo một **API token**. Token này
dùng làm mật khẩu khi upload, không dùng mật khẩu tài khoản.

---

## C.4. Công cụ build

```bash
pip install --upgrade build twine
```

- `build` — đóng gói mã nguồn thành các file phân phối.
- `twine` — upload các file đó lên PyPI/TestPyPI.

---

## C.5. Build

Từ thư mục gốc dự án (nơi có `pyproject.toml`):

```bash
python -m build
```

Sinh ra thư mục `dist/` với hai file:

- `*.tar.gz` — source distribution (sdist)
- `*.whl` — wheel đã build (`pip` ưu tiên dùng, cài nhanh hơn)

---

## C.6. Thử trên TestPyPI trước

```bash
python -m twine upload --repository testpypi dist/*
```

Khi được hỏi:

- username: `__token__`
- password: API token của TestPyPI ở mục C.3

Kiểm tra cài được từ một môi trường sạch:

```bash
pip install --index-url https://test.pypi.org/simple/ tinigit
tinigit -h
```

---

## C.7. Phát hành thật

Khi bản TestPyPI đã ổn:

```bash
python -m twine upload dist/*
```

Từ lúc này, ai cũng chạy được:

```bash
pip install tinigit
```

---

## C.8. Phát hành phiên bản sau

PyPI **từ chối** upload lại cùng một số phiên bản. Với mỗi lần phát hành tiếp
theo:

1. Tăng `version` trong `pyproject.toml` (`[project] version`).
2. Xoá `dist/` cũ rồi build lại: `python -m build`.
3. Lặp lại C.6 và C.7.

---

[← Phụ lục B: Đối chiếu Git thật](phu-luc-b-doi-chieu-git.md) | [Mục lục](MUC-LUC.md)
