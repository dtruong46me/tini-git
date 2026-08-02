# Modules — Giải thích chi tiết từng module mã nguồn

Thư mục này chứa tài liệu giải thích **từng module trong `src/tinigit/`**,
đánh số theo phase tương ứng trong [../PLAN.md](../PLAN.md).

Ba tài liệu ở cấp `docs/` trả lời ba câu hỏi khác nhau:

- [PRD.md](../PRD.md) — *tại sao dự án này tồn tại*
- [ARCHITECTURE.md](../ARCHITECTURE.md) — *mô hình tổng thể vận hành ra sao*
- [SPEC.md](../SPEC.md) — *format chính xác là gì*

Còn các file trong thư mục `modules/` này trả lời câu hỏi thứ tư: **tại sao
module này, ở mức code cụ thể, lại được viết như vậy** — đi vào từng
class/hàm, từng quyết định thiết kế, luôn giải thích lý do thay vì chỉ mô tả
lại những gì code đã thể hiện.

## Quy ước đặt tên

```
<số-thứ-tự-2-chữ-số>-<tên-module>.md
```

Số thứ tự khớp với **số phase trong PLAN.md**, không phải thứ tự file được
viết ra. Ví dụ `01-repository.md` giải thích `src/tinigit/repository.py`,
tương ứng Phase 1.

## Khi nào viết tài liệu cho một module

Viết sau khi phase tương ứng đã chuyển trạng thái "Done" trong PLAN.md — lúc
code đã ổn định. Viết tài liệu cho code còn có thể đổi cấu trúc sẽ khiến tài
liệu lạc hậu ngay sau đó.

## Cấu trúc thống nhất

Mỗi file trong thư mục này luôn đi theo đúng 6 phần, theo đúng thứ tự sau:

1. **Tổng quan** — module nằm ở file nào, thuộc phase nào, làm nhiệm vụ gì
   trong 1–2 câu.
2. **Tại sao cần module này** — vấn đề gì tồn tại nếu thiếu module này; nó
   giải quyết vấn đề gì trong bức tranh lớn hơn (tham chiếu ARCHITECTURE.md).
3. **Giải thích chi tiết** — đi qua từng class/hàm; với mỗi quyết định thiết
   kế đều trả lời "tại sao lại làm như vậy, tại sao không làm cách khác".
4. **Các quyết định thiết kế đáng chú ý** — liệt kê riêng những trade-off
   hoặc quy ước không hiển nhiên, đáng nhớ khi viết các module sau.
5. **Liên hệ với phần tiếp theo** — module này sẽ được các module/phase sau
   dùng lại như thế nào.
6. **Tham khảo** — link tới mã nguồn và các tài liệu liên quan
   (ARCHITECTURE.md, SPEC.md, PLAN.md).

## Danh sách module đã có tài liệu

| Số | Tài liệu | Module mã nguồn | Phase (PLAN.md) |
|---|---|---|---|
| 01 | [01-repository.md](01-repository.md) | `src/tinigit/repository.py` | Phase 1 — Filesystem, CLI & Repository |
