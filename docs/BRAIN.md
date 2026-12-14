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
