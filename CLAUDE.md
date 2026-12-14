# PhotoTK — hướng dẫn cho Claude

Đọc `docs/BRAIN.md` (quyết định, vấn đề mở, nhật ký) và `PROMPT.md` (yêu cầu đầy đủ) trước khi làm.

## Cấu trúc
- `phototk/__init__.py` — VERSION, ROOT, cấu hình mặc định (ghi đè bằng `config.json`).
- `phototk/filter.py` — Bước 1 lọc ảnh (OpenCV, đa tiến trình). CLI: `python -m phototk.filter IN OUT "Tên" [dd-mm-yyyy]`.
- `phototk/app.py` — giao diện tkinter + tab Feedback. Chạy: `python -m phototk` hoặc `run.bat`.

## Quy ước
- Không sửa/xóa ảnh gốc. Ảnh lỗi không được làm dừng cả lô.
- Test trên `Data_Training/data_learn_2` (86 ảnh, nhanh) trước khi phát hành.
- Khi chủ dự án nói "cải tiến": đọc `feedback/feedback.json` → sửa → đánh dấu `done` → tăng VERSION → cập nhật CHANGELOG.md + BRAIN.md → commit, tag `vX.Y.Z`, push.
- Cuối mỗi phiên: thêm nhật ký vào `docs/BRAIN.md`.
- Tối ưu token: đọc file theo đoạn cần thiết, xem ảnh bằng contact sheet thu nhỏ.
