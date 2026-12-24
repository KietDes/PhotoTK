# PhotoTK — hướng dẫn cho Claude

**Đọc `BO_NAO/BO_NAO.md` TRƯỚC TIÊN** (bộ não: mục tiêu, quy tắc, kiến thức, tiến độ, nhật ký) và làm theo mục "Đọc gì, theo thứ tự". Yêu cầu gốc: `1_Setup_Training/PROMPT.md`.

**Bộ não:** có quy tắc mới / chủ dự án duyệt điều gì / đổi công cụ / tiến độ thay đổi → ghi ngay vào `BO_NAO/BO_NAO.md`. Khi chủ dự án nói "Cập nhật bộ não" hoặc cuối phiên có thay đổi → cập nhật BO_NAO.md rồi chạy `python BO_NAO/sao_luu_bo_nao.py` (xuất chat ra `BO_NAO/LICH_SU_CHAT/`, sao lưu sang `C:\BO_NAO_BACKUP\4. Tool Chỉnh Hình\`).

## Cấu trúc
- `1_Setup_Training/` — mã nguồn, dữ liệu học, công cụ build (nằm trong git, trừ Data_Training).
  - `src/phototk/__init__.py` — VERSION, ROOT, DEFAULTS (ghi đè bằng `config.json` ở ROOT), OPTIONS (các module tích chọn).
  - `src/phototk/pipeline.py` — điều phối 1 lần chạy (`run`, `Control` tạm dừng/hủy, báo cáo). CLI: `PYTHONPATH=src python -m phototk.pipeline IN OUT "Tên" [dd-mm-yyyy] [filter=false color=true crop=true retouch=true fmt=png size=2560 keep=30 style=su_kien]`.
  - `src/phototk/filter.py` — module LỌC: phân tích từng ảnh + chấm điểm + chọn.
  - `src/phototk/tune.py` — module MÀU: đo Lab, thông số Camera Raw (hệ số K hiệu chỉnh trên PS 2022), đồng đều theo cảnh, `finish()` = cân bằng khép kín (đo lại sau Photoshop, bù phần lệch), góc nghiêng.
  - `src/phototk/crop.py` — module CROP: chọn bố cục theo ảnh (1/3 + khoảng nhìn, đối xứng, trung tâm, nhóm, đường dẫn — `scene`, `crop_box`), xoay an toàn (`safe_angle`), dáng người (GrabCut), vùng tay, khung đúng tỉ lệ tuyệt đối (`pixel_rect`), không kéo dãn.
  - `src/phototk/retouch.py` — module RETOUCH: mụn, da 3 dải tần, cân màu mặt, răng, tông da (tính bản thu nhỏ, áp theo dải).
  - `src/phototk/look.py` — LỚP MÀU da tự điều tiết theo từng ảnh (`skin_look`), thanh kéo (`adjust`), chọn 5 ảnh khó + nội suy mẫu (`pick_hard`, `blend`). `src/phototk/tuner.py` — cửa sổ chỉnh mẫu.
  - `src/phototk/styles.py` — 6 lớp màu (kiểu chỉnh). `src/phototk/ps.py` — Photoshop qua COM + JSX Camera Raw Filter.
  - `src/phototk/edit.py` — chỉnh + xuất từng ảnh theo module đã chọn (JPG/PNG, giữ nguyên pixel mặc định).
  - `src/phototk/faces.py` — YuNet (mặt) + MediaPipe Face Landmarker; model trong `models/`.
  - `src/phototk/gdrive.py` — link Drive công khai + Gmail (OAuth, `google/credentials.json`).
  - `src/phototk/app.py` — giao diện tkinter (ô tích module, Tạm dừng/Hủy, nhật ký từng bước) + tab Feedback.
  - `src/phototk/updater.py` — tự cập nhật: đọc `version.json` trên nhánh main, tải mã của tag `vX.Y.Z`. `install.py` — lối tắt, kiểm tra Photoshop/Drive.
  - `tools/build_app.py` + `SETUP.bat` — dựng bộ cài ở %LOCALAPPDATA%\PhotoTK_build, xuất zip, ghi `version.json` (`--full` làm lại runtime). `tools/measure.py` — đo độ đều sáng/màu + contact sheet trước/sau.
- `TKUP_Photo_Share/` — (ngoài git, đã chia sẻ link Drive) `PhotoTK_Setup_vX.zip` + HUONG_DAN.txt. Link thư mục ghi trong `version.json` (`setup_url`).
- Máy người dùng: cài vào `%USERPROFILE%\PhotoTK` (runtime/, app/phototk, models/, config.json, style.json, settings.json, feedback/, google/, reports/).

## Phát hành bản mới (không cần GitHub Release, không cần `gh`)
Tăng VERSION → thêm mục `## vX.Y.Z` vào CHANGELOG.md → `python tools/build_app.py` (ghi version.json + zip vào TKUP_Photo_Share, tự xóa zip cũ) → commit → tag `vX.Y.Z` → `git push origin main --tags`. App trên MỌI máy (từ v2.0.0) tự thấy bản mới lúc mở, hỏi 1 câu rồi tự cài. requirements.txt đổi thì app mở link bộ cài đầy đủ.

## SAU MỖI PHIÊN CÓ THAY ĐỔI (chủ dự án yêu cầu 23-12-2026, làm không cần hỏi lại)
1. Lưu bộ não: cập nhật `BO_NAO/BO_NAO.md` + chạy `python BO_NAO/sao_luu_bo_nao.py`.
2. Cải tiến version trên máy chủ dự án: build → cài vào `%USERPROFILE%\PhotoTK` (app phải đang đóng; đang mở thì nhờ chủ dự án đóng).
3. Cập nhật thư mục gửi đi `TKUP_Photo_Share` (chỉ giữ bộ cài mới nhất) + commit, tag, push để các máy khác nhận thông báo và tự cập nhật.

## Quy ước
- Smart App Control đang BẬT trên máy chủ dự án: không tạo/gọi .exe chưa ký (pip.exe, PyInstaller, venv launcher). Dùng `python -m pip`, chạy bằng pythonw.exe gốc của Python.
- OpenCV < 5. MediaPipe cài `--no-deps`. Không xóa rồi ghi lại nhanh trong thư mục Google Drive (mất file) — cài qua thư mục tạm.
- Không sửa/xóa ảnh gốc. Ảnh lỗi không được làm dừng cả lô.
- Test trước khi phát hành: ~14-18 ảnh (data_learn_2 + ảnh studio) qua pipeline, `python tools/measure.py OUT sheet.jpg IN` (lệch chuẩn sáng mặt phải nhỏ), xem contact sheet trước/sau + soi da 100%.
- Mặc định giữ nguyên số pixel ảnh; KHÔNG bao giờ kéo dãn ảnh (crop = cắt pixel, thu nhỏ = 1 hệ số).
- Feedback người dùng ghi trong `%USERPROFILE%\PhotoTK\feedback\feedback.json` (máy đã cài).
- KHÔNG xóa/ghi đè thư mục app khi app đang chạy.
- Khi chủ dự án nói "cải tiến": đọc feedback → sửa → đánh dấu `done` → tăng VERSION → cập nhật CHANGELOG.md + BO_NAO.md → chạy build_app.py → cài lên máy → commit, tag `vX.Y.Z`, push.
- Cuối mỗi phiên: thêm nhật ký vào BO_NAO/BO_NAO.md + chạy script sao lưu. (`docs/BRAIN.md` chỉ là nhật ký cũ.)
- Tối ưu token: đọc file theo đoạn cần thiết, xem ảnh bằng contact sheet thu nhỏ.
