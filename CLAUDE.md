# PhotoTK — hướng dẫn cho Claude

Đọc `1_Setup_Training/docs/BRAIN.md` (quyết định, vấn đề mở, kế hoạch, nhật ký) và `1_Setup_Training/PROMPT.md` (yêu cầu đầy đủ) trước khi làm.

## Cấu trúc
- `1_Setup_Training/` — mã nguồn, dữ liệu học, công cụ build (nằm trong git, trừ Data_Training).
  - `src/phototk/__init__.py` — VERSION, ROOT, cấu hình mặc định (ghi đè bằng `config.json` ở ROOT).
  - `src/phototk/filter.py` — Bước 1 lọc ảnh + `run()` toàn quy trình. CLI: `PYTHONPATH=src python -m phototk.filter IN OUT "Tên" [dd-mm-yyyy]`.
  - `src/phototk/tune.py` — đo màu, học gu (`style.json`), tính thông số Camera Raw (hệ số K đã hiệu chỉnh trên PS 2022), góc nghiêng, khung crop.
  - `src/phototk/ps.py` — Photoshop qua COM (comtypes, dynamic) + JSX Camera Raw Filter.
  - `src/phototk/faces.py` — YuNet (mặt) + MediaPipe Face Landmarker (nhắm mắt/cười); model trong `models/`.
  - `src/phototk/retouch.py` — xóa mụn, làm mịn da Gaussian tách tần số, tông trắng hồng (chạy sau Photoshop).
  - `src/phototk/edit.py` — Bước 2: Photoshop → TIFF tạm → retouch → JPEG nhẹ.
  - `src/phototk/gdrive.py` — Bước 3: link Drive công khai + Gmail (OAuth, `google/credentials.json`).
  - `src/phototk/app.py` — giao diện tkinter + tab Feedback.
  - `tools/build_app.py` + `SETUP.bat` — học gu màu + đóng gói `2_PhotoTK_App` (`--full` làm lại runtime).
- `2_PhotoTK_App/` — bản portable (KHÔNG nằm trong git): `PhotoTK.bat`, `runtime/` (Python 3.12 đã ký số + thư viện), `app/phototk`, `config.json`, `style.json`, `feedback/`, `reports/`.

## Quy ước
- Smart App Control đang BẬT trên máy chủ dự án: không tạo/gọi .exe chưa ký (pip.exe, PyInstaller, venv launcher). Dùng `python -m pip`, chạy bằng pythonw.exe gốc của Python.
- OpenCV < 5. MediaPipe cài `--no-deps`. Không xóa rồi ghi lại nhanh trong thư mục Google Drive (mất file) — cài qua thư mục tạm.
- Không sửa/xóa ảnh gốc. Ảnh lỗi không được làm dừng cả lô.
- Test trên `1_Setup_Training/Data_Training/data_learn_2` (nhanh: lấy ~14 ảnh) trước khi phát hành; xem contact sheet trước/sau.
- Feedback người dùng ghi trong `2_PhotoTK_App/feedback/feedback.json`.
- Khi chủ dự án nói "cải tiến": đọc feedback → sửa → đánh dấu `done` → tăng VERSION → cập nhật CHANGELOG.md + BRAIN.md → chạy build_app.py → commit, tag `vX.Y.Z`, push.
- Cuối mỗi phiên: thêm nhật ký vào BRAIN.md.
- Tối ưu token: đọc file theo đoạn cần thiết, xem ảnh bằng contact sheet thu nhỏ.
