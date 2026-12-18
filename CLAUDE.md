# PhotoTK — hướng dẫn cho Claude

**Đọc `BO_NAO/BO_NAO.md` TRƯỚC TIÊN** (bộ não: mục tiêu, quy tắc, kiến thức, tiến độ, nhật ký) và làm theo mục "Đọc gì, theo thứ tự". Yêu cầu gốc: `1_Setup_Training/PROMPT.md`.

**Bộ não:** có quy tắc mới / chủ dự án duyệt điều gì / đổi công cụ / tiến độ thay đổi → ghi ngay vào `BO_NAO/BO_NAO.md`. Khi chủ dự án nói "Cập nhật bộ não" hoặc cuối phiên có thay đổi → cập nhật BO_NAO.md rồi chạy `python BO_NAO/sao_luu_bo_nao.py` (xuất chat ra `BO_NAO/LICH_SU_CHAT/`, sao lưu sang `C:\BO_NAO_BACKUP\4. PhotoTK\`).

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
  - `src/phototk/updater.py` — cập nhật từ xa qua GitHub Releases; `install.py` — tạo lối tắt, kiểm tra Photoshop/Drive.
  - `tools/build_app.py` + `SETUP.bat` — học gu màu + dựng bản cài ở %LOCALAPPDATA%\PhotoTK_build, xuất zip (`--full` làm lại runtime).
- `TKUP_Photo_Share/` — (ngoài git) `PhotoTK_Setup_vX.zip` (bộ cài đầy đủ) + `PhotoTK_update_vX.zip` (gói cập nhật) + HUONG_DAN.txt.
- Máy người dùng: cài vào `%USERPROFILE%\PhotoTK` (runtime/, app/phototk, models/, config.json, style.json, feedback/, google/, reports/).

## Phát hành bản mới
Tăng VERSION → build_app.py → commit + tag → GitHub Release tag `vX.Y.Z` đính kèm CẢ HAI zip. App người dùng tự thấy nút "Cập nhật" (nếu requirements.txt không đổi; đổi thì họ cài lại bộ đầy đủ).

## Quy ước
- Smart App Control đang BẬT trên máy chủ dự án: không tạo/gọi .exe chưa ký (pip.exe, PyInstaller, venv launcher). Dùng `python -m pip`, chạy bằng pythonw.exe gốc của Python.
- OpenCV < 5. MediaPipe cài `--no-deps`. Không xóa rồi ghi lại nhanh trong thư mục Google Drive (mất file) — cài qua thư mục tạm.
- Không sửa/xóa ảnh gốc. Ảnh lỗi không được làm dừng cả lô.
- Test trên `1_Setup_Training/Data_Training/data_learn_2` (nhanh: lấy ~14 ảnh) trước khi phát hành; xem contact sheet trước/sau.
- Feedback người dùng ghi trong `%USERPROFILE%\PhotoTK\feedback\feedback.json` (máy đã cài).
- KHÔNG xóa/ghi đè thư mục app khi app đang chạy.
- Khi chủ dự án nói "cải tiến": đọc feedback → sửa → đánh dấu `done` → tăng VERSION → cập nhật CHANGELOG.md + BO_NAO.md → chạy build_app.py → commit, tag `vX.Y.Z`, push.
- Cuối mỗi phiên: thêm nhật ký vào BO_NAO/BO_NAO.md + chạy script sao lưu. (`docs/BRAIN.md` chỉ là nhật ký cũ.)
- Tối ưu token: đọc file theo đoạn cần thiết, xem ảnh bằng contact sheet thu nhỏ.
