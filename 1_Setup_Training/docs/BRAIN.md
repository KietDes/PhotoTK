# BRAIN — nhật ký kỹ thuật cũ (v0.1–v1.0)

> Từ 18-12-2026 bộ não chính là `BO_NAO/BO_NAO.md` ở gốc dự án. File này chỉ để tra cứu lịch sử.

## Quyết định đã chốt
- App local Windows, Python + tkinter. Không dùng AI trả phí: mọi phân tích chạy offline.
- Bước 2 chỉnh ảnh bằng Adobe Photoshop (máy hiện tại: Photoshop 2022) qua COM + JSX + Camera Raw, thông số tính riêng từng ảnh.
- Xuất JPG nhẹ mà nét (dự kiến cạnh dài 2560px, chất lượng ~82-85).
- Thư mục xuất `dd-mm-yyyy_Tên sự kiện` (Windows cấm `/`). Ngày nhập tay, mặc định hôm nay — EXIF máy ảnh có thể sai (data_learn_1 ghi 2019).
- Thư mục xuất nằm trong Google Drive Desktop: tool không upload, chỉ lấy link qua Drive API + gửi mail qua Gmail API (OAuth, miễn phí).
- Tỉ lệ crop: 16:9, 9:16, 3:4, 4:3. Mặc định 4:3/3:4 (cắt ít nhất từ 3:2); 16:9/9:16 khi người chiếm phần hẹp của khung.
- Cấu trúc: 1_Setup_Training (dev, git) + 2_PhotoTK_App (portable, ngoài git, tạo bởi SETUP.bat).
- Smart App Control BẬT: chỉ dùng exe đã ký (python/pythonw gốc). Không PyInstaller.
- Photoshop điều khiển qua comtypes (thuần Python). Hệ số Camera Raw đo trên PS 23.5.1: +1EV≈+17 L*, Temp+1≈+0.25 b*, Tint+1≈+0.2 a*, Vibr+1≈+0.065 chroma.
- Gu màu mục tiêu: `Data_Training/6 Preset_hình mẫu tham khảo` (sáng, sạch, trung tính hơi ấm). Logo vàng ~#E0B444.

## Vấn đề mở
- Dò nhắm mắt bằng Haar không tin cậy (báo sai nhiều ngoài trời) → v0.x thay bằng MediaPipe Face Landmarker.
- Chưa có bộ ảnh "đã chọn/đã chỉnh tay" làm chuẩn để đo độ chính xác lọc.
- Chưa có GitHub CLI; push qua Git Credential Manager. Bản portable chưa đưa lên GitHub Release (237 MB).
- Chỉnh màu mới ở mức "thống kê": chưa có che vùng (mask) riêng cho mặt/da; chưa bảo vệ màu logo/backdrop riêng.
- Crop 16:9 đôi khi cắt mất phần trên tòa nhà/backdrop — cần dò backdrop/chữ để giữ.
- ~10 giây/ảnh trên Photoshop: có thể tăng tốc bằng crop+resize trước khi xoay.

## Nhật ký phiên
### 14-12-2026
- Đánh giá ý tưởng, chốt PROMPT.md, khảo sát Data_Training (428 JPG Canon EOS RP 6240×4160).
- Build v0.1.0: UI + lọc ảnh offline + báo cáo + feedback. Hiệu chỉnh: eyes-closed chỉ trừ điểm, blur_abs=120.
- Tiếp theo: v0.2 Photoshop (COM/JSX/Camera Raw) + crop tỉ lệ + xuất JPG nhẹ.

## KẾ HOẠCH PHIÊN TIẾP THEO (chuẩn bị 14-12-2026)
Bắt đầu phiên: đọc file này → đọc `feedback/feedback.json` (nếu có) → hỏi chủ dự án đã chạy thử v0.1 chưa, kết quả thế nào.

### Việc chủ dự án cần xác nhận/chuẩn bị
1. Tỉ lệ crop: 16:9, 9:16, 3:4, **4:3** — đúng không?
2. (Nếu có) bộ ảnh đã chọn/đã chỉnh tay của data_learn_1/2 để làm chuẩn so sánh.
3. Cho v0.3: tạo Google Cloud project, bật Drive API + Gmail API, tạo OAuth Client (Desktop app), tải `credentials.json` để vào thư mục app (Claude hướng dẫn từng bước).

### v0.2 — Chỉnh ảnh bằng Photoshop — ĐÃ XONG 18-12-2026 (trừ file PhotoTK.atn: thay bằng JSX tạo động)
- [ ] `phototk/ps.py`: kết nối Photoshop 2022 qua COM (`pywin32`, `win32com.client.Dispatch("Photoshop.Application")`), chạy JSX bằng `DoJavaScript`; tự khởi động lại khi treo; bỏ qua ảnh lỗi.
- [ ] `phototk/tune.py`: tính thông số Camera Raw riêng từng ảnh từ chỉ số đã đo (L, hi, cast, histogram) → kéo về thống kê màu của 8 ảnh mẫu trong `6 Preset_hình mẫu tham khảo` (đo một lần, lưu `style.json`). Thông số: Exposure, Contrast, Highlights, Shadows, Whites, Blacks, Temp, Tint, Vibrance, Texture, NR.
- [ ] JSX: mở ảnh → Camera Raw Filter (executeAction `Adobe Camera Raw Filter` với descriptor) → xoay thẳng → crop → resize → lưu JPG tạm chất lượng cao.
- [ ] Crop tự động: chọn tỉ lệ gần hướng ảnh gốc nhất, đặt khung giữ toàn bộ mặt người (bounding box mặt + lề), không cắt đầu/tay.
- [ ] Xoay thẳng: dò đường thẳng (Hough) trên backdrop/sân khấu, chỉ sửa khi lệch 0.5–5°.
- [ ] Xuất cuối bằng Python: cạnh dài 2560px, JPEG progressive, quality ~82–85, sRGB, sharpen nhẹ sau resize; mục tiêu 0.5–1.2 MB.
- [ ] Tạo file `PhotoTK.atn` (action nền) để chủ dự án tự mở/sửa.
- [ ] Test data_learn_2 → xem contact sheet trước/sau so với ảnh mẫu → chỉnh hệ số.

### v0.3 — Drive + Gmail
- [ ] OAuth 1 lần (`google-api-python-client`, `google-auth-oauthlib`), token lưu local (đã có trong .gitignore).
- [ ] Chờ Drive Desktop đồng bộ xong (đếm file trong thư mục trên Drive = số file local).
- [ ] Tìm folder theo tên → set quyền anyone/reader → lấy webViewLink.
- [ ] Gửi mail theo mẫu: HÌNH ẢNH SỰ KIỆN / LINK HÌNH ẢNH / NGƯỜI GỬI: PhotoTK.

### v0.4 — Lọc thông minh hơn (offline)
- [ ] Thay dò mắt Haar bằng MediaPipe Face Landmarker (blendshape eyeBlink) → khôi phục loại "nhắm mắt".
- [ ] Phân loại cảnh 5W1H bằng CLIP offline (open_clip) → đảm bảo mỗi nhóm cảnh có ảnh.
- [ ] Dò logo bằng ORB so khớp với `LHU&ASU-VIET 1@.png`.

### v1.0 — Đóng gói
- [ ] PyInstaller → thư mục portable `PhotoTK_vX.Y.Z` + GitHub Release (cài `gh` hoặc upload tay).
- [ ] Test trên data_learn_1 (342 ảnh) + một máy khác.

### 18-12-2026
- Dời cấu trúc thư mục: 1_Setup_Training + 2_PhotoTK_App. Data_Training nằm trong 1_Setup_Training.
- Tìm ra nguyên nhân "Smart App Control blocked": SAC chặn pip.exe/venv launcher chưa ký → bỏ run.bat, đóng gói runtime Python đã ký số. Đã thử: PhotoTK.bat mở app, không có sự kiện chặn.
- Tham khảo Magimir (haicaoyun.vn): mạnh về retouch da/makeup/xóa vật thể (không phù hợp tiêu chí "chân thực"), color matching từ ảnh mẫu + đồng bộ màu cả album (đã áp dụng qua style.json).
- Build v0.2.0: tune.py, ps.py, edit.py, tools/build_app.py, SETUP.bat. Lỗi gặp: OpenCV 5 bỏ CascadeClassifier → khóa <5.
- Tiếp theo: v0.3 Drive + Gmail (cần credentials.json); cân nhắc mask mặt sáng hơn nhẹ; tăng tốc PS.

### 18-12-2026 (phiên 2) — v0.3.0 + v0.4.0
- Feedback chủ dự án trên 86 ảnh v0.2: ảnh chảy (đen bị nâng lên 21), ám vàng (Temp +15..40), lọc rác (giữ 77%), crop 16:9 cắt đầu, muốn da mịn trắng hồng (tham khảo video retouch "#gaussian" = tách tần số), giao diện theo TKUP (logo cắt từ bảng nhận diện → src/phototk/assets/logo_dark.png).
- Phát hiện: da trong data_learn_2 vốn hồng tím (RGB ~193/139/154, a*≈23, b*≈1) → không được kéo da về b* cao (gây vàng).
- Thêm faces.py (YuNet + MediaPipe, models/ trong 1_Setup_Training), retouch.py, gdrive.py; viết lại tune.params theo histogram và filter chấm điểm.
- MediaPipe 1.4 cài `--no-deps` (+ matplotlib, absl-py, flatbuffers, protobuf<5, attrs) — không kéo opencv-contrib/jax.
- Lỗi build: rmtree + cài lại site-packages trong thư mục Google Drive làm mất file (PIL chỉ còn 1 file) → cài qua thư mục tạm rồi chép đè + bước kiểm tra import.
- Vấn đề mở: v0.3 chưa thử thật (cần credentials.json); "nhặt rác/xóa vật thể" trong ảnh chưa làm (cần mô hình phân đoạn, và không được làm sai lệch sự kiện); Photoshop Action .atn vẫn thay bằng JSX tạo động.
- Tiếp theo: chủ dự án tạo credentials.json → thử gửi link; chạy bộ ảnh thật, nhận feedback về độ mịn da / màu.

### 18-12-2026 (phiên 3) — v1.0.0
- Feedback: retouch làm biến dạng/mất chi tiết quanh mặt; da phải trắng hồng vừa phải; crop theo bố cục (1/3, toàn-trung-cận, không dư thiếu); mail mặc định kiet.nt@share4happy.com; bộ cài 1 file + cập nhật từ xa (chủ phát hành, người dùng nhận); không lưu dữ liệu thừa.
- Quyết định: KHÔNG làm .exe cài đặt — Smart App Control (đang bật ở máy chủ dự án) chặn mọi .exe chưa ký số; ký số cần chứng chỉ trả phí. Dùng zip + .bat (cmd không bị SAC chặn) + pythonw.exe đã ký của Python.
- Cập nhật từ xa = GitHub Releases của repo công khai KietDes/PhotoTK; chỉ chủ repo phát hành được.
- Sự cố: build dọn 2_PhotoTK_App khi app v0.4 đang chạy -> xóa một phần runtime/DLLs và settings.json/reports (vào thùng rác Drive). Đã sửa: bỏ qua file khóa, không dừng build.
- Việc còn chờ chủ dự án: (1) tạo GitHub Release v1.0.0 đính kèm 2 file zip; (2) Google OAuth credentials.json để bật link Drive + mail (gợi ý loại "Internal" nếu share4happy.com là Google Workspace -> không hết hạn 7 ngày).

### 18-12-2026 (phiên 3, tiếp) — phát hành v1.0.0
- Đã cài GitHub CLI 2.108 (winget, `C:\Program Files\GitHub CLI\gh.exe`). Chờ chủ dự án đăng nhập: `gh auth login --web` (nhập mã 8 ký tự).
- Sau khi đăng nhập: `gh release create v1.0.0 2_PhotoTK_App/PhotoTK_Setup_v1.0.0.zip 2_PhotoTK_App/PhotoTK_update_v1.0.0.zip --repo KietDes/PhotoTK` (tag v1.0.0 đã push).
- Google Cloud Console chặn vì tài khoản chưa bật xác minh 2 bước (bắt buộc từ 20-10-2026). Chủ dự án bật 2SV xong mới tạo được: project -> bật Drive API + Gmail API -> OAuth consent (Internal nếu Workspace) -> OAuth client "Desktop app" -> tải JSON thành `%USERPROFILE%\PhotoTK\google\credentials.json` (và `1_Setup_Training/google/` khi chạy dev; không đưa lên git).
- Quy ước mới: mỗi phiên/mỗi bản cập nhật đều ghi nhật ký vào BRAIN.md + CHANGELOG.md rồi commit/push.
