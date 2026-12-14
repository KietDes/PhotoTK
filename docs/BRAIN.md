# BRAIN — bộ nhớ dự án PhotoTK

## Quyết định đã chốt
- App local Windows, Python + tkinter. Không dùng AI trả phí: mọi phân tích chạy offline.
- Bước 2 chỉnh ảnh bằng Adobe Photoshop (máy hiện tại: Photoshop 2022) qua COM + JSX + Camera Raw, thông số tính riêng từng ảnh.
- Xuất JPG nhẹ mà nét (dự kiến cạnh dài 2560px, chất lượng ~82-85).
- Thư mục xuất `dd-mm-yyyy_Tên sự kiện` (Windows cấm `/`). Ngày nhập tay, mặc định hôm nay — EXIF máy ảnh có thể sai (data_learn_1 ghi 2019).
- Thư mục xuất nằm trong Google Drive Desktop: tool không upload, chỉ lấy link qua Drive API + gửi mail qua Gmail API (OAuth, miễn phí).
- Tỉ lệ crop: 16:9, 9:16, 3:4, 4:3 (giả định 4:3 — chờ chủ dự án xác nhận).
- Gu màu mục tiêu: `Data_Training/6 Preset_hình mẫu tham khảo` (sáng, sạch, trung tính hơi ấm). Logo vàng ~#E0B444.

## Vấn đề mở
- Dò nhắm mắt bằng Haar không tin cậy (báo sai nhiều ngoài trời) → v0.x thay bằng MediaPipe Face Landmarker.
- Chưa có bộ ảnh "đã chọn/đã chỉnh tay" làm chuẩn để đo độ chính xác lọc.
- Chưa có GitHub CLI; push qua Git Credential Manager.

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

### v0.2 — Chỉnh ảnh bằng Photoshop (ưu tiên)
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
