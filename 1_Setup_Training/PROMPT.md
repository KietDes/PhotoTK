# DỰ ÁN: PhotoTK — Hệ thống lọc & chỉnh ảnh sự kiện tự động

## Mục tiêu
App chạy local trên Windows tên "PhotoTK v[x.y.z]": nhận thư mục ảnh sự kiện → lọc ảnh đạt chuẩn → chỉnh bằng Photoshop → xuất JPG vào thư mục tôi chọn (nằm trong Google Drive) → lấy link Drive công khai → gửi mail.
**Không dùng dịch vụ AI trả phí.** Mọi phân tích chạy offline, miễn phí trên máy.

## Tài nguyên có sẵn
- Repo: https://github.com/KietDes/PhotoTK.git
- Dữ liệu mẫu: `G:\My Drive\000BOSUA\4. Tool Chỉnh Hình\Data_Training`
  - `data_learn_1` (342 ảnh), `data_learn_2` (86 ảnh): ảnh JPG gốc Canon EOS RP 6240×4160 — dùng làm bộ test lọc/chỉnh.
  - `6 Preset_hình mẫu tham khảo` (8 ảnh): gu màu mục tiêu — sáng, sạch, trung tính hơi ấm, vùng tối được nâng, màu tươi vừa phải.
  - `BrandManualGuide-LHU-Expand (1).pdf` + `LHU&ASU-VIET 1@.png`: bộ nhận diện + logo (vàng ~#E0B444; mã màu chuẩn lấy từ brand manual).
- Máy hiện tại: Windows 11, Python 3.12, Git, Adobe Photoshop 2022.

## Kiến trúc & đóng gói
- Python + giao diện desktop đơn giản. Đóng gói portable: copy thư mục sang máy khác, bấm `PhotoTK.exe` là chạy (máy đích cần có Photoshop).
- Cấu hình trong `config.yaml` (ngưỡng lọc, tỉ lệ crop, kích thước/chất lượng xuất, màu thương hiệu), không hard-code.
- Ổn định: ảnh lỗi không làm dừng cả lô; Photoshop treo → khởi động lại và chạy tiếp; có log, thanh tiến trình, chạy được 1000+ ảnh.
- Tối ưu code & token: module nhỏ, rõ ràng; phân tích trên ảnh thu nhỏ để chạy nhanh.

## Giao diện
1. Chọn thư mục ảnh đầu vào
2. Chọn thư mục xuất (thư mục trong Google Drive)
3. Tên sự kiện
4. Ngày sự kiện (mặc định hôm nay — KHÔNG lấy theo EXIF vì đồng hồ máy ảnh có thể sai, vd data_learn_1 ghi năm 2019)
5. Gmail người nhận (nhiều mail, phân cách dấu phẩy)
6. Nút RUN + tiến trình + báo cáo (vào / giữ / loại / lý do)
7. Tab "Feedback": ghi chú cải tiến, lưu thời gian + nội dung vào `feedback/feedback.json`
- Tiêu đề cửa sổ: "PhotoTK v[version]"

## BƯỚC 1 — LỌC ẢNH (offline, miễn phí)
Đọc đúng hướng ảnh theo EXIF Orientation. Chấm điểm từng ảnh:
1. Độ nét: đo độ nét vùng mặt/chủ thể (OpenCV) — loại ảnh out nét, nhòe mặt, rung tay.
2. Khoảnh khắc: nhắm mắt, méo mặt (MediaPipe Face Landmarker).
3. Bố cục: chủ thể lệch; cắt đầu/tay/chân sai chỗ (MediaPipe Pose); ảnh chụp nhầm (chân, mặt đất, nghiêng quá mức).
4. Ánh sáng: quá tối, cháy sáng, ám màu nặng (histogram, gray-world).
5. Nội dung & 5W1H: phân loại cảnh bằng mô hình CLIP mã nguồn mở chạy offline (toàn cảnh, sân khấu/backdrop, phát biểu, ký kết/trao tặng, ảnh nhóm, khách mời hàng đầu, khán giả, hoạt động/tương tác, check-in/banner).
6. Thương hiệu: phát hiện logo/backdrop bằng so khớp đặc trưng với file logo; ảnh có logo bị che/méo/cắt dở bị trừ điểm.

Quy tắc giữ ảnh:
- Bộ ảnh cuối phủ đủ 5W1H: mỗi nhóm cảnh ở mục 5 có ít nhất 1–2 ảnh tốt nhất; ưu tiên khách mời hàng đầu, sân khấu, khoảnh khắc chính.
- Ảnh chụp liên tiếp cùng khung hình (perceptual hash + thời gian chụp) → giữ 1 tấm điểm cao nhất.
- Ảnh lỗi cứu được (thiếu sáng, lệch màu, nghiêng) → giữ để chỉnh; không cứu được (mờ nặng, nhắm mắt) → loại.
- Tối thiểu giữ [30]% tổng số ảnh; thiếu thì nâng dần ảnh "cứu được" điểm cao nhất.
- KHÔNG xóa/sửa file gốc. Ghi `report.csv` (tên ảnh, điểm, nhóm cảnh, giữ/loại, lý do).

## BƯỚC 2 — CHỈNH ẢNH (Adobe Photoshop)
- Python phân tích từng ảnh → tính thông số Camera Raw riêng (Exposure, Contrast, Highlights, Shadows, Whites, Blacks, Temp, Tint, Vibrance, Texture, Noise Reduction) để kéo ảnh về gu của bộ ảnh mẫu và đồng nhất cả sự kiện.
- Python điều khiển Photoshop qua COM (pywin32) chạy script JSX: mở ảnh → Camera Raw Filter với thông số đã tính → xoay thẳng → crop → resize → lưu.
- Kèm file Action `PhotoTK.atn` (bước nền) để tôi tự mở/sửa trong Photoshop; tool dùng action này trước khi áp thông số riêng.
- Tiêu chí:
  - Ánh sáng: mặt đủ sáng, rõ chi tiết; không cháy mặt/áo trắng/màn hình; vùng tối còn chi tiết; tổng thể cân bằng.
  - Màu: da tự nhiên; áo/backdrop/logo đúng màu thật; khử ám xanh/vàng đèn hội trường; đồng nhất cả bộ.
  - Độ nét: mắt/mặt rõ; sharpen nhẹ, không viền gắt; khử nhiễu vừa phải, không bệt da.
  - Tương phản: chủ thể nổi vừa đủ; giữ chi tiết sáng-tối; không gắt, không phẳng.
  - Căn chỉnh: thẳng đường chân trời/sân khấu/backdrop; không cắt mất đầu/tay/chi tiết quan trọng; giữ bối cảnh.
  - Chân thực: không biến dạng mặt/dáng/biểu cảm, không thêm/xóa người, hạn chế làm mịn da.
  - Thương hiệu: logo/backdrop đúng màu nhận diện, chữ không méo, không thêm hiệu ứng.
- Crop: tool tự chọn tỉ lệ & bố cục hợp lý nhất cho từng ảnh, chỉ trong các tỉ lệ: 16:9, 9:16, 3:4, 4:3. Giữ chủ thể và mặt người trong khung.

## XUẤT FILE
- Luôn xuất JPG, sRGB.
- Ưu tiên nhẹ mà vẫn nét: cạnh dài [2560] px, JPEG progressive, chất lượng ~[82–85], mục tiêu ~[0.5–1.2] MB/ảnh; sharpen nhẹ cho màn hình sau khi resize.
- Thư mục: `[thư mục tôi chọn]/dd-mm-yyyy_Tên sự kiện/` (Windows không cho dấu `/`).

## BƯỚC 3 — DRIVE & EMAIL (miễn phí)
- Thư mục xuất nằm sẵn trong Google Drive (Drive for Desktop) → tool KHÔNG upload; chỉ chờ Drive đồng bộ xong (đếm đủ số file trên Drive).
- Dùng Google Drive API tìm thư mục vừa tạo → đặt quyền "Bất kỳ ai có link đều xem được" → lấy link.
- Gửi mail qua Gmail API (cùng lần đăng nhập Google):
  Tiêu đề: [PhotoTK] Hình ảnh sự kiện <Tên sự kiện>
  Nội dung:
    HÌNH ẢNH SỰ KIỆN: <Tên sự kiện>
    LINK HÌNH ẢNH: <link Drive>
    NGƯỜI GỬI: PhotoTK
- Đăng nhập Google 1 lần/máy (OAuth), token lưu local, không đưa lên GitHub.

## QUẢN LÝ DỰ ÁN ("BỘ NÃO")
- `CLAUDE.md`: kiến trúc, quy ước code, cách build/release.
- `docs/BRAIN.md`: quyết định đã chốt, vấn đề mở, nhật ký từng phiên (ngày, đã làm, việc tiếp theo).
- `CHANGELOG.md`: thay đổi theo version (SemVer).
- Khi tôi nói "cải tiến": đọc `feedback.json` → đề xuất danh sách sửa → làm → đánh dấu đã xử lý → tăng version → commit, tag, GitHub Release kèm bản đóng gói.
- Không đẩy ảnh mẫu, token, credentials lên GitHub (.gitignore).

## LỘ TRÌNH
- v0.1: UI + lọc ảnh offline + report.csv + tạo thư mục đúng tên (copy ảnh giữ lại).
- v0.2: Photoshop (COM + JSX + Camera Raw) + Action PhotoTK.atn + crop tỉ lệ + xuất JPG nhẹ.
- v0.3: Drive link + Gmail.
- v0.4: phân loại cảnh CLIP + 5W1H + logo.
- v1.0: đóng gói portable, test trên data_learn_1/2, phát hành.

Mỗi giai đoạn test trên `Data_Training` trước khi lên version.
