# CHANGELOG — PhotoTK

## v2.1.0 — 23-12-2026 (crop có bố cục, lớp màu tự điều tiết, chỉnh mẫu bằng thanh kéo, chọn nơi xuất)
Yêu cầu chủ dự án: crop phải có bố cục (1/3, đối xứng, trung tâm, đường dẫn), không cắt xiên, không phải lúc nào cũng
nhét người vào giữa; màu chưa hài hòa ("tone hồng thì tấm nào cũng hồng quá"), phải tự tăng giảm theo từng ảnh; thêm
chế độ tự chỉnh mẫu bằng thanh kéo trên 5 ảnh khó nhất; cho chọn xuất trên máy (offline) hay Google Drive.
- **Crop chọn bố cục theo từng ảnh** (`crop.crop_box`, `crop.scene`): đo hướng mặt (YuNet), độ đối xứng của cảnh, điểm tụ
  của đường dẫn. Một người quay mặt sang bên -> đường 1/3 + chừa khoảng nhìn phía trước mặt; người chụp đã đặt lệch ->
  về đường 1/3 gần nhất (không kéo ngược vào giữa); cảnh đối xứng + nhìn thẳng -> trục đối xứng giữa khung; từ 2 người ->
  nhóm cân giữa; chụp cận nhìn thẳng -> trung tâm; có điểm tụ -> không cắt mất điểm tụ. Đường mắt gần 1/3 trên.
  Đổi sang tỉ lệ hẹp hơn làm mất nhiều ảnh bị trừ điểm nặng. Nhật ký ghi rõ bố cục đã chọn cho từng ảnh.
- **Hết cắt xiên**: chỉ xoay thẳng khi cột bên trái và bên phải nghiêng CÙNG hướng (loại méo phối cảnh do chụp ngước/chúi)
  và việc xoay không buộc khung co vào cắt đầu ai (`crop.safe_angle`).
- **Màu**: nguyên nhân "hồng quá" = tông da đích cũ lệch tím (b* thấp hơn a* nhiều) + cân trắng bị kéo theo tông đó.
  Nay cân trắng về TRUNG TÍNH; tông da đích nằm trong dải da tự nhiên (b* xấp xỉ a*); Beauty = hồng nhẹ, không ám hồng cả ảnh.
- **Lớp màu tự điều tiết** (`look.skin_look`, chạy sau cân bằng, không phụ thuộc ô Retouch): chỉ đi một phần quãng đường tới
  tông đích; da đã đậm màu / cảnh ấm -> bớt hồng; da lệch hồng tím -> thêm ấm; lệch vàng -> bớt vàng; da tối -> không ép trắng.
  Đo 18 ảnh thử: da từ (a* 10–26, b* 0–10) về (a* 12–22, b* 9–20). Nhật ký ghi liều và lý do từng ảnh.
- **Chỉnh mẫu** (ô tích tùy chọn, `tuner.py`): app chọn 5 ảnh khó nhất, mỗi ảnh một kiểu ánh sáng; hiện cửa sổ có 8 thanh kéo
  (Sáng, Tương phản, Vùng sáng, Vùng tối, Nhiệt độ, Tint, Độ rực, Lớp màu da), xem trước tức thì, giữ chuột để so với bản tự
  động. Phần chênh so với bản tự động được áp cho cả lô theo độ giống nhau về ánh sáng (`look.blend`).
- **Nơi xuất**: chọn "Trên máy (offline)" hoặc "Google Drive (lấy link gửi đi)"; mỗi nơi nhớ một thư mục; thư mục chưa có thì
  hỏi rồi tạo. Xuất trên máy thì ô gửi mail tự tắt.
- Lớp màu da chỉ xử lý vùng quanh người (không quét cả tấm 26–60MP).

## v2.0.0 — 23-12-2026 (mỗi việc một module tích chọn, sáng đều cả lô, giữ nguyên pixel, JPG/PNG, tự cập nhật)
Yêu cầu chủ dự án: tool chưa thân thiện/hiệu quả/chính xác; chế độ bị trùng lặp; ảnh "cái sáng cái tối"; crop lụi,
cắt đầu cắt đuôi; xuất ra mờ bệt; thêm JPG/PNG, giới hạn 5000, hủy/dừng lệnh, nhật ký từng bước; đóng gói chắc chắn.
- **Module tích chọn** thay 4 chế độ trùng lặp: ☑ Lọc (tự nhập giữ bao nhiêu % hoặc bao nhiêu ảnh) ☑ Cân bằng sáng + màu
  ☑ Crop bố cục ☑ Retouch da — bật/tắt độc lập, kết hợp tùy ý. Chỉ tích Lọc = chép nguyên file gốc của ảnh được chọn.
- **Cân bằng trước, lớp màu sau**: Photoshop Camera Raw cân sáng/cân trắng -> app ĐO LẠI ảnh đã chỉnh (sáng mặt chủ thể,
  điểm trắng) và bù phần còn lệch bằng đường cong vùng trung (giữ điểm đen/trắng, không cháy, không bệt) -> rồi mới phủ
  lớp màu của kiểu chỉnh. Mọi ảnh về cùng mức sáng mặt (đo trên 18 ảnh thử: lệch chuẩn sáng mặt trong cùng bộ giảm rõ).
- **Crop nhẹ tay, đúng tỉ lệ tuyệt đối**: khung pixel nguyên a·k × b·k (4:3, 3:4, 16:9, 9:16), không bao giờ kéo dãn/bóp;
  khung crop >= 80% ảnh gốc (người chụp đã chọn khung, app chỉ gọt tỉ lệ + chỉnh bố cục); không cắt đầu/người;
  ảnh không crop nổi mà không cắt người thì giữ khung gốc (3:2 của máy ảnh).
- **Giữ nguyên chất lượng**: mặc định GIỮ NGUYÊN số pixel (trước: ép về 2560px nên mờ), JPEG chất lượng 93 4:4:4, mã hóa
  1 lần, giữ hồ sơ màu + EXIF. Có thể chọn 4000px / 2560px khi cần nhẹ. Tông da tính trên bản thu nhỏ rồi áp theo dải
  -> ảnh 60MP không tốn vài GB RAM.
- **Xuất JPG hoặc PNG** (chọn trên giao diện).
- **Tối đa 5000 ảnh mỗi lần chạy** (nhiều hơn: làm 5000 ảnh đầu và báo rõ còn lại từ file nào); Photoshop được dọn bộ nhớ
  đệm mỗi 25 ảnh để chạy lô dài không ì.
- **⏸ Tạm dừng / ▶ Tiếp tục / ■ Hủy**; Hủy được cả khi đang chờ Drive đồng bộ. Đóng app khi đang chạy có hỏi lại.
- **Nhật ký từng bước** (có giờ, có màu): từng ảnh phân tích, từng ảnh bị loại + lý do, từng ảnh chỉnh với thông số
  Photoshop, crop, mức cân bằng trước→sau, số mặt retouch, kích thước, dung lượng, thời gian.
- Giao diện 2 cột (trái: 3 bước chọn; phải: nút chạy + tiến độ + nhật ký), luôn vừa màn hình laptop.
- **Sửa lỗi ngầm**: Photoshop khởi động chậm trả "Server execution failed" -> trước đây app ÂM THẦM bỏ chỉnh màu; nay thử
  lại 4 lần, không được thì báo rõ và dùng bộ cân bằng dự phòng. Lỗi gửi mail không còn làm mất thông báo ảnh đã xuất.
  Kiểm tra trước khi chạy: thư mục xuất phải trong Drive + đã kết nối Google nếu tích gửi mail; thư mục xuất không trùng ảnh gốc.
- **Cập nhật từ xa không cần GitHub Release**: app đọc `version.json` trên GitHub lúc mở (và mỗi 30 phút), có bản mới thì
  hỏi 1 câu rồi tự tải mã của tag đó, kiểm tra (đúng version, đúng thư viện, biên dịch được) rồi mới thay và mở lại.
- **Bộ cài**: báo rõ nếu chưa giải nén zip; chờ đóng app thay vì ép tắt; thay sạch bản cũ (runtime/app/models) nhưng giữ
  settings, feedback, config, kết nối Google; gỡ nhãn "tải từ Internet"; tự kiểm tra chạy được trước khi báo xong.
- Mã: tách `crop.py` (bố cục), `pipeline.py` (điều phối); `filter.py` chỉ còn phân tích + lọc.

## v1.2.1 — 21-12-2026 (không sót ảnh PNG + nút Dừng)
Feedback trong app: "chỉnh 245 tấm mà chỉ chỉnh có 205 tấm"; "thêm nút dừng lệnh chỉnh".
- Nguyên nhân sót ảnh: thư mục có 242 file = 205 JPG + 37 PNG (ảnh nộp online); app chỉ đọc .jpg/.jpeg nên bỏ qua
  toàn bộ PNG mà không báo. Nay nhận JPG, PNG, TIFF, WebP; PNG nền trong suốt được ghép lên nền trắng (cả trong
  Photoshop lẫn chế độ chỉ retouch); đầu mỗi lần chạy log rõ "Tìm thấy N ảnh (x JPG, y PNG)", file bị bỏ qua, thư mục con không đọc.
- Hai file trùng tên khác đuôi (IMG_1.jpg + IMG_1.png) không còn ghi đè nhau (file sau thêm hậu tố _png).
- Nút ■ DỪNG cạnh RUN: làm xong ảnh đang dở rồi dừng, giữ ảnh đã chỉnh, ghi báo cáo (ảnh chưa chỉnh ghi "CHƯA CHỈNH"), không gửi mail.
- Thông báo cuối ghi rõ: tìm thấy / giữ / đã xuất, cảnh báo nếu có ảnh lỗi khi chỉnh.

## v1.2.0 — 19-12-2026 (crop vừa người, màu không bệt, nét hơn, trắng răng, chế độ chỉ retouch)
Feedback chủ dự án (bộ ảnh tốt nghiệp studio nền trắng "Test Chỉnh"): crop nhỏ quá, crop cắt người, màu bệt,
mặt lệch tone do ánh đèn, cần trắng răng vừa phải, ảnh ra mờ/out nét; thêm chế độ chỉ retouch.
- Crop: chủ thể vừa khung (40–85%), khoảng trống trên đầu 4–14% (trước: mắt luôn ở 1/3 -> thừa nền, người nhỏ);
  không cắt ngang thân người ở mép trái/phải; dò vùng tay (khối da dưới mặt) -> không cắt ngang/sát tay;
  mép dưới đặt theo tỉ lệ cơ thể đo lại trên ảnh thật (ngực / giữa đùi / đủ chân, tránh eo-tay, gối, cổ chân).
- Màu: nhận ra ảnh nền trắng studio (high-key) -> không kéo tối cả ảnh (trước −0.6 EV), chỉ ghìm highlight nhẹ
  (trước −60 làm nền thành xám, ảnh bệt). Highlights tối đa −45 cho mọi kiểu. Beauty: tương phản +5, độ rõ 0, nâng trắng nhẹ hơn.
- Retouch: cân màu đều trên mặt — xoay sắc độ các mảng lệch màu do đèn (vàng/xanh một bên má, trán) về màu da
  chung, giữ khối sáng tối; trắng răng vừa phải (chỉ trong lòng miệng, bỏ lợi/lưỡi, giảm vàng ~55%, sáng thêm ≤ +6 L*).
- Nét: làm nét đầu ra sau thu nhỏ + retouch (chỉ kênh sáng, bỏ nhiễu nhỏ); JPEG chất lượng 88, 4:4:4
  (không giảm màu -> viền áo xanh/vàng, mắt, chữ không nhòe). Dung lượng ~0.5–0.9 MB/ảnh 2560px.
- Chế độ mới "Chỉ retouch da": không lọc, không chỉnh màu, không crop/xoay; chỉ mụn, da, màu da đều, răng (+ thu về 2560px).

## v1.1.1 — 18-12-2026 (retouch: sạch mà thật, không bệt)
Feedback chủ dự án (7 ảnh chân dung studio): da cần thật, sạch, đẹp — không mịn quá, cũng không để mụn.
- Viết lại làm mịn: tách 3 dải tần — vân da/lỗ chân lông giữ 100%, chỉ giảm dải trung (loang, sần, thâm) theo mức của kiểu chỉnh, khối sáng tối giữ nguyên -> hết da nhựa/bệt.
- Xóa mụn mới: tìm đốm nhỏ TỐI hơn hoặc ĐỎ hơn da xung quanh (trước chỉ tìm đốm tối, sót mụn đỏ); bỏ qua nếp nhăn/viền dài; vá bằng màu da quanh + giữ vân da.
- Dịu vùng đỏ quanh mụn, giảm một phần bóng dầu (gồm cả đốm bóng cháy trắng ở mũi/trán, không tạo viền).
- Ảnh trắng đen: vẫn retouch (mặt nạ theo độ sáng), không bị nhuộm màu da.
- Dò mặt: mặt rất to (ảnh cận chân dung) YuNet bỏ sót -> dò lại trên ảnh thu nhỏ.

## v1.1.0 — 18-12-2026 (chậm mà chắc: sửa méo/cháy/trắng/ám màu/người đi ngang/bố cục + 2 chế độ)
Feedback chủ dự án (14 ảnh lễ ký kết LHU & Tuổi Trẻ, data_learn_1): tấm méo, tấm cháy, tấm trắng, tấm người đi ngang, tấm không bố cục, tấm vàng, tấm xanh; lọc chưa chuẩn, chỉnh chưa đều. Gửi kèm 4 ảnh mẫu tone trắng hồng.
- Nguyên nhân chính đã sửa: độ sáng mặt lấy trung vị 6 mặt lớn nhất (gồm khán giả tối phía sau) -> đẩy phơi sáng +1.2 EV -> cháy/trắng bệch. Nay chỉ đo MẶT CHỦ THỂ (mặt lớn nhất + mặt cỡ >= 60%).
- Chỉnh nhẹ tay: phơi sáng có vùng chết, giới hạn −0.6..+0.7 EV; ảnh đã có vùng cháy (màn LED, cửa sổ) chỉ +0.3 EV, mặt tối được mở bằng Shadows + nâng riêng vùng da. Highlights/Shadows/Vibrance/Clarity không còn mặc định ở mức tối đa.
- Cân trắng mới: theo điểm trắng (áo trắng, trần, tường trắng; bỏ vùng cháy) 60% + da mặt 40%, vùng chết ±2, giới hạn Temp ±24, Tint ±10. Hết đo nhầm tường be/gỗ (trước: tấm xanh −20 / tấm vàng).
- Đồng đều theo cảnh: ảnh chụp liền nhau cùng ánh sáng dùng chung cân trắng (70% trung vị nhóm), phơi sáng kéo về trung vị nhóm.
- Tông da TRẮNG HỒNG theo ảnh mẫu chủ dự án (đo được da L*≈80, a*≈14, b*≈2–5): da đích L* 78, a* 14, b* 5; áp cho mọi vùng da cùng người (mặt + cổ + vai + tay) để không "mặt trắng cổ vàng"; nâng sáng theo tỉ lệ (giữ khối), giới hạn +9 L*, −7 b* mỗi ảnh.
- Xoay thẳng: đo cạnh ĐỨNG ở giữa ảnh (LSD) thay cho cạnh ngang (bị méo phối cảnh), 0.4–3.5°, phải >= 60% độ dài cạnh đồng ý.
- Lọc: phát hiện người đi ngang / đầu sát máy / vật chắn (khối nhòe có chi tiết che >= 18% khung hoặc >= 35% nửa dưới) -> loại.
- Bố cục: không cắt ngang đầu bất kỳ ai (kể cả mặt nhỏ), phạt crop sâu và cắt gối mạnh hơn.
- 2 chế độ mới trên giao diện: "Lọc + chỉnh đủ N ảnh" (giữ đúng N ảnh đẹp nhất; thiếu thì cứu dần ảnh lỗi nhẹ -> trùng khung -> lỗi nặng) và "Chỉnh hết tất cả (không lọc)". Chế độ cũ "Lọc tự động 30–45%" vẫn giữ.
- config.json chỉ chứa phần ghi đè ("override"); bản cập nhật không còn bị thông số cũ đè.
- Thư mục phát hành đổi tên `2_PhotoTK_App` -> `TKUP_Photo_Share` (để chia sẻ cho người khác).
- Thử: 14 ảnh lỗi data_learn_1 (49 giây) + 14 ảnh data_learn_2 chế độ đủ 6 ảnh (23 giây).
- **Sửa trong v1.1.0 (cùng version, theo yêu cầu chủ dự án)** — lỗi da: vệt sọc dọc giữa mặt + mảng loang trắng ở ảnh nhóm. Nguyên nhân: tông da xử lý theo khung chữ nhật quanh thân từng người, mép khung người bên cạnh cắt ngang mặt; mặt nạ màu da bật/tắt gắt. Sửa: vùng ảnh hưởng hình bầu dục mềm, mặt nạ màu làm mờ rộng, trộn lượng chỉnh giữa nhiều người -> không còn mép cứng.
- **6 kiểu chỉnh** (ô "Kiểu chỉnh" trên app, `styles.py`): Sự kiện không flash (tự nhiên, mặc định), Sự kiện có flash (ghìm vùng sáng mặt, mở nền tối, trả ấm cho da), Buổi tối (giữ không khí đêm, giữ một phần ánh vàng, khử nhiễu mạnh, nới ngưỡng lọc), Studio (cân trắng tuyệt đối, nền sạch, nét), Film (đen bạc, sáng mềm, bão hòa thấp, split toning, hạt), Beauty (trắng hồng theo ảnh mẫu). Trắng hồng chỉ còn ở Beauty/Studio, các kiểu khác da tự nhiên.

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
