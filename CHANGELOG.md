# CHANGELOG — PhotoTK

## v0.1.0 — 14-12-2026
- Giao diện tkinter: chọn thư mục vào/ra, tên sự kiện, ngày (mặc định hôm nay), Gmail, RUN, tiến trình.
- Bước 1 lọc ảnh offline (OpenCV): độ nét (vùng mặt / vùng nét nhất), phơi sáng, cháy sáng, ám màu, cắt mặt, nghi nhắm mắt (chỉ trừ điểm), gom ảnh trùng khung (dHash + thời gian chụp), giữ tối thiểu 30%.
- Sao chép ảnh giữ lại vào `<thư mục xuất>/dd-mm-yyyy_Tên sự kiện/`; báo cáo `reports/<tên>.csv`.
- Tab Feedback lưu `feedback/feedback.json` (thời gian, version, nội dung).
- Thử trên data_learn_2: 86 ảnh → giữ 66, 18 giây.
