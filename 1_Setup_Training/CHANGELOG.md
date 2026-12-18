# CHANGELOG — PhotoTK

## v0.2.0 — 18-12-2026
- Cấu trúc mới: `1_Setup_Training` (mã nguồn, dữ liệu học, SETUP.bat) và `2_PhotoTK_App` (bản portable, copy sang máy khác là chạy).
- Sửa lỗi Smart App Control chặn file: bỏ run.bat/venv/pip.exe; app chạy bằng pythonw.exe đã ký số trong `runtime/`.
- Bước 2 chỉnh ảnh bằng Photoshop (COM + JSX + Camera Raw Filter): thông số riêng từng ảnh (Exposure ưu tiên khuôn mặt, Highlights, Shadows, Contrast, Temp/Tint, Vibrance, Clarity, Sharpen, khử nhiễu theo ISO).
- Học gu màu từ 8 ảnh mẫu -> `style.json` (tương tự tính năng "color matching / batch sync" của Magimir).
- Xoay thẳng tự động (0.4–3°), crop theo 4:3 / 16:9 / 3:4 / 9:16 giữ trọn mặt người.
- Xuất JPG progressive sRGB, cạnh dài 2560px, chất lượng 84 (~0.4–1.3 MB/ảnh).
- Báo cáo thêm cột tỉ lệ, góc xoay, dung lượng, thông số Camera Raw.
- Thử: 14 ảnh data_learn_2 ~10 giây/ảnh.

## v0.1.0 — 14-12-2026
- Giao diện tkinter: chọn thư mục vào/ra, tên sự kiện, ngày (mặc định hôm nay), Gmail, RUN, tiến trình.
- Bước 1 lọc ảnh offline (OpenCV): độ nét (vùng mặt / vùng nét nhất), phơi sáng, cháy sáng, ám màu, cắt mặt, nghi nhắm mắt (chỉ trừ điểm), gom ảnh trùng khung (dHash + thời gian chụp), giữ tối thiểu 30%.
- Sao chép ảnh giữ lại vào `<thư mục xuất>/dd-mm-yyyy_Tên sự kiện/`; báo cáo `reports/<tên>.csv`.
- Tab Feedback lưu `feedback/feedback.json` (thời gian, version, nội dung).
- Thử trên data_learn_2: 86 ảnh → giữ 66, 18 giây.
