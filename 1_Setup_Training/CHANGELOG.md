# CHANGELOG — PhotoTK

## v1.0.0 — 18-12-2026 (phát hành)
- Retouch an toàn: chỉ vùng da thật theo 478 điểm mốc MediaPipe (trừ mắt, lông mày, môi, tóc mái, viền mặt) -> hết biến dạng/mất chi tiết quanh mặt. Gaussian tách tần số giữ 85% kết cấu, làm đều màu chỉ trong vùng da.
- Tông da trắng hồng theo đích (L*~72, a*~14, b*~11), giới hạn mỗi bước (không lố); histogram tổng thể giữ chuẩn.
- Crop theo bố cục: giữ trọn đầu mọi người, mắt chủ thể ở đường 1/3, chủ thể theo 1/3 (đơn) hoặc cân giữa (nhóm), chiếm 35–75% khung (không dư/thiếu), không cắt ngang gối/cổ chân, tự chọn toàn/trung/cận và 1 trong 4 tỉ lệ; ảnh 1 người có thể chuyển khung dọc.
- Mail: luôn gửi tới kiet.nt@share4happy.com (cấu hình `mail_to`), ô "Gửi thêm tới" tùy chọn.
- Không lưu dữ liệu thừa: file TIFF tạm trong %TEMP% và xóa ngay; chỉ giữ 5 báo cáo gần nhất; bỏ file .bak.
- Bộ cài: `PhotoTK_Setup_v1.0.0.zip` -> "Cai dat PhotoTK.bat" cài vào %USERPROFILE%\PhotoTK (không cần Admin/Python), tạo lối tắt Desktop + Start Menu, kiểm tra Photoshop/Google Drive, có "Go cai dat PhotoTK.bat".
- Cập nhật từ xa: app tự kiểm tra GitHub Releases (repo công khai); có bản mới -> nút "Cập nhật" tải `PhotoTK_update_vX.zip` (vài MB) và tự mở lại. Bản cần thư viện mới -> báo tải bộ cài đầy đủ.
- Build trong %LOCALAPPDATA%\PhotoTK_build (ngoài Google Drive); 2_PhotoTK_App chỉ chứa bộ cài + gói cập nhật.
- Thử: 86 ảnh data_learn_2 -> 33 ảnh, 137 giây; Lp5 6.3, Lp95 92.2, b* -3, không cháy sáng.

## v0.4.0 — 18-12-2026 (lọc thông minh hơn + sửa theo feedback v0.2)
Feedback chủ dự án (chạy 86 ảnh): ảnh "chảy", ám vàng, lọc còn rác, crop cắt đầu/xiên, muốn da mịn trắng hồng, giao diện đẹp theo TKUP.
- Lọc: dò mặt bằng OpenCV YuNet, nhắm mắt/cười/há miệng bằng MediaPipe Face Landmarker (offline, miễn phí).
  Loại: mờ (so với trung vị cả lô), nhắm mắt (mặt chính hoặc >=40% mặt), cắt mặt, không có chủ thể rõ (chỉ giữ 1–2 ảnh toàn cảnh nét nhất).
  Gom trùng chặt hơn: dHash 256-bit + màu thu nhỏ; chụp liên tiếp <=12 giây nới ngưỡng. Giữ trong khoảng 30%–45%.
  Thử data_learn_2: 86 → 34 ảnh (trước: 66).
- Chỉnh màu theo histogram (hiệu chỉnh độ nhạy Blacks/Whites/Highlights/Contrast trên PS 2022): điểm đen ~6, vùng sáng ~90,
  mặt sáng ~66, cân trắng về trung tính hơi mát (không đẩy ấm >+6). Kết quả 86 ảnh: Lp5 20.8→7.3, cháy 3%→1%, b +2→-2.5.
- Retouch da (Python, sau Photoshop): xóa mụn/đốm nhỏ (inpaint), làm mịn kiểu Gaussian tách tần số (giữ 70% kết cấu), tông da trắng hồng.
- Crop: dùng mọi khuôn mặt, không cắt đầu (chừa 0.9 chiều cao mặt phía trên); 16:9/9:16 chỉ khi chủ thể gọn. Xoay thẳng chỉ khi đa số đường ngang đồng ý (0.7–2.5°).
- Giao diện mới theo bộ nhận diện TKUP (logo, xanh #003B8E/#0A84FF, vàng #FFC928), nét trên màn hình DPI cao.
- Đóng gói: mang theo models/, cài thư viện qua thư mục tạm (tránh Google Drive làm mất file), tự kiểm tra runtime; config.json tự cập nhật khi đổi version (bản cũ .bak).

## v0.3.0 — 18-12-2026 (Drive + Gmail)
- `gdrive.py`: OAuth 1 lần (google/credentials.json → token.json), chờ Drive for Desktop đồng bộ đủ ảnh, đặt quyền "ai có link đều xem", lấy link, gửi Gmail theo mẫu HÌNH ẢNH SỰ KIỆN / LINK HÌNH ẢNH / NGƯỜI GỬI: PhotoTK.
- Tab "Google Drive & Gmail" hướng dẫn tạo credentials.json + nút Kết nối Google; ô chọn gửi mail khi xong. (Chưa thử thật: cần credentials.json của chủ dự án.)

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
