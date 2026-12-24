# BỘ NÃO DỰ ÁN — PhotoTK

> File này là trí nhớ chính của dự án. Mở phiên mới (máy nào cũng được): AI đọc file này **trước tiên**.
> Có quy tắc mới / chủ dự án duyệt điều gì / đổi công cụ / tiến độ thay đổi → ghi **ngay** vào đây.
> Cuối phiên hoặc khi chủ dự án nói "Cập nhật bộ não": sửa file này rồi chạy `python BO_NAO/sao_luu_bo_nao.py`.
> Cập nhật lần cuối: 23-12-2026 (phiên 10: thêm video hướng dẫn 2 phút trong TKUP_Photo_Share; v2.1.0: crop chọn bố cục theo ảnh, lớp màu da tự điều tiết, chỉnh mẫu 5 ảnh bằng thanh kéo, chọn nơi xuất offline/Drive; chờ chủ dự án duyệt ảnh + mở công khai thư mục Drive + Google OAuth).

---

## 1. Dự án là gì, mục tiêu
**PhotoTK** = app Windows chạy offline (Python + tkinter), tự động xử lý ảnh sự kiện:
1. **Lọc** ảnh đạt chuẩn (nét, không nhắm mắt, không cắt mặt, bỏ trùng/chụp liên tiếp, giữ 30–45%, đủ cảnh 5W1H).
2. **Chỉnh** bằng Adobe Photoshop (Camera Raw Filter qua COM/JSX, thông số riêng từng ảnh theo histogram) → xoay thẳng → crop theo bố cục (16:9, 9:16, 3:4, 4:3) → retouch da (Gaussian tách tần số, trắng hồng vừa phải).
3. **Xuất** JPG nhẹ mà nét vào thư mục chủ dự án chọn (trong Google Drive) tên `dd-mm-yyyy_Tên sự kiện` → lấy link Drive công khai → gửi mail (luôn gửi tới **kiet.nt@share4happy.com**).

Chủ dự án (KietDes) phát hành bản mới lên GitHub; người dùng khác cài bằng bộ cài và bấm "Cập nhật" trong app.
- Repo công khai: https://github.com/KietDes/PhotoTK (identity commit: `KietDes <KietDes@users.noreply.github.com>`).
- Yêu cầu gốc đầy đủ: `1_Setup_Training/PROMPT.md`.

## 2. Đọc gì, theo thứ tự
1. **File này** (`BO_NAO/BO_NAO.md`).
2. `CLAUDE.md` (gốc dự án) — cấu trúc mã + quy ước ngắn.
3. `1_Setup_Training/CHANGELOG.md` — đã làm gì ở từng version.
4. Feedback người dùng: `%USERPROFILE%\PhotoTK\feedback\feedback.json` (máy đã cài app).
5. Khi cần chi tiết mã: đọc đúng module trong `1_Setup_Training/src/phototk/` (đọc theo đoạn, tiết kiệm token).
6. Chỉ khi cần chi tiết cũ: `BO_NAO/LICH_SU_CHAT/` (lịch sử chat đã xuất ra Markdown). `1_Setup_Training/docs/BRAIN.md` là nhật ký kỹ thuật cũ (v0.1–v1.0), không cần đọc nếu file này đủ.

Sau khi đọc: kiểm tra thư mục (`git status`, `git log --oneline -5`, `ls TKUP_Photo_Share`) rồi tóm tắt cho chủ dự án.

## 3. Quy tắc bắt buộc (chủ dự án đã chốt)
- **Không dùng AI/dịch vụ trả phí.** Mọi phân tích chạy offline, miễn phí.
- Chỉnh ảnh bằng **Photoshop** (máy chủ dự án: Photoshop 2022 v23.5.1).
- **Xuất JPG hoặc PNG (chọn trên app), mặc định GIỮ NGUYÊN số pixel** (chủ dự án 23-12: "giữ nguyên chất lượng, pixel", chê bản 2560px mờ bệt). JPEG q93 4:4:4, progressive, giữ ICC + EXIF, mã hóa 1 lần. Có lựa chọn 4000/2560px khi cần nhẹ.
- Tỉ lệ crop: 16:9, 9:16, 3:4, 4:3; crop theo bố cục (1/3, đối xứng, đường dẫn, toàn/trung/cận). **Không cắt đầu, không dư, không thiếu.** (v2.0: ảnh không crop nổi mà không cắt người thì giữ khung gốc 3:2 của máy.)
- Da: mịn vừa phải (không bệt, không biến dạng, giữ chi tiết quanh mặt), **trắng hồng nhưng không lố**, histogram tổng thể chuẩn. Chấp nhận chậm hơn để đẹp hơn.
- **Tone trắng hồng chuẩn = 4 ảnh mẫu chủ dự án gửi 18-12** (chân dung studio): da L*≈80, a*≈14, b*≈2–5, nền vẫn giữ tương phản (tóc, mắt đậm). Áp cho cả mặt + cổ + tay.
- **"Chậm mà chắc"**: ưu tiên chất lượng hơn tốc độ. Lỗi không được có: méo (nghiêng), cháy, trắng bệch, người đi ngang/vật che, không bố cục, ám vàng, ám xanh (sai nhiệt độ màu); các ảnh cùng cảnh phải đều màu.
- **Không phải lúc nào cũng trắng hồng**: 6 kiểu chỉnh chọn trên app (`styles.py`): sự kiện không flash (mặc định, tự nhiên), có flash, buổi tối, studio, film, beauty (= trắng hồng theo ảnh mẫu).
- Sửa lỗi trong cùng version khi chủ dự án yêu cầu "không phát sinh version".
- **Mỗi tính năng là 1 module tích chọn** (23-12, thay 4 chế độ trùng lặp): ☑ Lọc (chủ dự án TỰ NHẬP giữ bao nhiêu % hoặc số ảnh) ☑ Cân bằng sáng + màu ☑ Crop ☑ Retouch; chọn lớp màu; JPG/PNG; kích thước.
- **Cân bằng hình ảnh trước, lớp màu sau** (23-12): cả lô phải ĐỀU sáng ("không phải cái sáng cái tối") — cân sáng theo mặt chủ thể, đo lại sau khi chỉnh, rồi mới phủ lớp màu.
- **KHÔNG BAO GIỜ kéo dãn/bóp ảnh**; crop đúng tỉ lệ, có bố cục, không "crop lụi", không cắt đầu cắt đuôi (23-12).
- **Tối đa 5000 ảnh mỗi lần chạy.** Có **Tạm dừng / Hủy**. **Nhật ký từng bước** chạy từng dòng dưới thanh tiến độ.
- **Làm chắc chắn, không tạm bợ**; cần CHÍNH XÁC, DỄ DÙNG, HIỆU QUẢ. Chủ động lên mạng tham khảo cách làm chuẩn.
- **SAU MỖI PHIÊN CÓ THAY ĐỔI (không cần hỏi lại)**: (1) lưu bộ não; (2) cài bản mới lên máy chủ dự án, xóa bản cũ; (3) cập nhật thư mục gửi đi `TKUP_Photo_Share` + commit/tag/push để các máy khác được báo có bản mới và tự cập nhật.
- Mọi sửa đổi chất lượng áp cho TẤT CẢ kiểu chỉnh. Luôn trắng răng vừa phải (không vàng, không giả). Mặt lệch tone do đèn -> cân đều.
- Crop: người vừa khung, không thừa khoảng trên đầu, không cắt người (thân, tay) ở bất kỳ mép nào.
- Thư mục xuất do chủ dự án tự chọn (trong Google Drive); tool chỉ lấy link Drive, không upload.
- **Mail: làm xong luôn gửi tới kiet.nt@share4happy.com** (config `mail_to`), có thể gửi thêm người khác.
- **Không lưu dữ liệu thừa**: chỉ đọc từ nơi được chọn, ghi tới nơi được chọn; không backup/file tạm còn sót; báo cáo chỉ giữ 5 lần gần nhất.
- **Không sửa/xóa ảnh gốc.** Ảnh lỗi không được làm dừng cả lô.
- 1 thư mục dự án tổng (lưu máy + đẩy GitHub) gồm: `1_Setup_Training` (mã, dữ liệu học, build) và `TKUP_Photo_Share` (mọi thứ để chia sẻ cho người khác: bộ cài + gói cập nhật + hướng dẫn). Cái gì không liên quan thì xóa.
- Đóng gói: bộ cài 1 file, máy khác tải về bấm là cài; cập nhật từ xa (chủ phát hành, người khác chỉ dùng).
- Mỗi lần "cải tiến": đọc feedback → sửa → đánh dấu done → tăng VERSION → CHANGELOG + bộ não → build → cài lên máy → commit, tag `vX.Y.Z`, push (KHÔNG cần GitHub Release nữa).
- **Ghi bộ não mỗi phiên/mỗi thay đổi** (file này) và chạy script sao lưu.
- Giao diện theo nhận diện **TKUP** (logo `src/phototk/assets/logo_dark.png`; NAVY #003B8E, SKY #0A84FF, YEL #FFC928).
- Bảo mật: không đưa `credentials.json`/`token.json`/lịch sử chat lên GitHub; Claude không nhập mật khẩu/mã xác minh thay chủ dự án.

- (23-12-2026) Crop phải CÓ BỐ CỤC, chọn theo từng ảnh: 1/3 (có khoảng nhìn), đối xứng, trung tâm, đường dẫn — không phải lúc nào cũng đưa người vào giữa; không cắt xiên.
- (23-12-2026) Màu phải HÀI HÒA: cân bằng sáng trước, rồi đổ lớp màu VỪA PHẢI, liều tự tăng giảm theo từng ảnh (không "tấm nào cũng hồng").
- (23-12-2026) Chỉnh mẫu là TÙY CHỌN: chủ dự án tích thì mới hiện thanh kéo trên 5 ảnh khó nhất; không tích thì app tự làm.
- (23-12-2026) Nơi xuất do chủ dự án chọn: trên máy (offline) hoặc Google Drive; không ép xuất vào Drive.
- (23-12-2026) KHÔNG chụp màn hình máy chủ dự án để kiểm tra giao diện (dễ dính cửa sổ riêng tư); kiểm tra bằng số đo widget.

## 4. Kiến thức kỹ thuật đã tìm ra
- **Smart App Control (SAC) BẬT** trên máy chủ dự án: chặn mọi .exe chưa ký (pip.exe, venv launcher, PyInstaller, installer tự làm). → Dùng `python -m pip`, runtime = bản sao python.exe/pythonw.exe gốc (đã ký); bộ cài = zip + `.bat`. Ký số cần chứng chỉ trả phí (~200–400 USD/năm) → không làm .exe.
- Kiểm tra SAC chặn gì: Event Log CodeIntegrity (sự kiện 3033/3077).
- **OpenCV phải < 5** (v5 bỏ CascadeClassifier). **MediaPipe cài `--no-deps`** (+ matplotlib, absl-py, flatbuffers, protobuf<5, attrs) để không kéo opencv-contrib/jax.
- **Google Drive làm mất file** khi xóa rồi ghi lại nhanh (rmtree + cài lại site-packages) → build/cài qua thư mục tạm ngoài Drive (`%LOCALAPPDATA%\PhotoTK_build`), rồi chép.
- Thư mục Claude tự tạo trong %APPDATA%/%LOCALAPPDATA% bị ảo hóa (chỉ app Claude thấy) → app người dùng cài vào `%USERPROFILE%\PhotoTK`.
- **KHÔNG xóa/ghi đè thư mục app khi app đang chạy** (sự cố 18-12: build xóa một phần runtime v0.4 + settings.json, file vào thùng rác Drive).
- Hệ số Camera Raw đo trên PS 23.5: +1EV ≈ +17 L*; Temp+1 ≈ +0.25 b*; Tint+1 ≈ +0.2 a*; Vibr+1 ≈ +0.065 chroma; Bk12 −1 ≈ −0.14 Lp5; Wh12 −1 ≈ −0.08 Lp95; Hi12 −1 ≈ −0.086 Lp95; Cr12 +1 ≈ −0.12 Lp5.
- Đích màu v1.1 (tune.TARGET): mặt chủ thể L* 63, Lmed 50, Lp5 5; phơi sáng −0.6..+0.7 EV có vùng chết, ảnh có vùng cháy chỉ +0.3; cân trắng = điểm trắng 60% + da 40%, vùng chết ±2, Temp ±24, Tint ±10; da retouch đích L* 78, a* 14, b* 5 (tối đa +9 L*, −7 b*).
- **Bài học v1.0**: đo sáng mặt bằng trung vị nhiều mặt (gồm khán giả tối) làm đẩy sáng +1.2 EV -> cháy/trắng. Chỉ đo mặt chủ thể. Ảnh sự kiện có màn LED: mặt thật sự tối (L*≈37) vì máy đo theo màn -> mở bằng Shadows + nâng vùng da, KHÔNG đẩy Exposure cả ảnh.
- Cân trắng theo "vùng gần trung tính" đo nhầm tường be/gỗ -> dùng vùng sáng gần trung tính (chroma<12, L 55–97).
- Đo "vật che khung" phải ở độ phân giải giải mã JPEG (~3000px), ở 1600px không phân biệt được.
- Xoay thẳng theo cạnh đứng vùng giữa ảnh (LSD); cạnh ngang bị méo phối cảnh.
- **Bài học retouch**: KHÔNG dùng khung chữ nhật/ngưỡng gắt cho mặt nạ da — ảnh nhóm bị vệt sọc giữa mặt, da loang. Dùng vùng bầu dục mềm (tính lưới 1/8 rồi phóng mượt) × mặt nạ màu làm mờ rộng, trộn lượng chỉnh giữa nhiều người. Luôn soi cận mặt ảnh NHÓM khi thử.
- **Retouch v1.1.1 (chủ dự án: "thật, sạch, đẹp, đừng mịn quá, đừng để mụn")**: tách 3 dải tần (mịn: σ≈fw/130, trung: σ≈fw/25 KHÔNG dùng mặt nạ cho lớp nền, giảm dải trung 1−0.6×smooth); mụn = (nền trung vị − L) + 0.9×(a − nền a) > 4.5, diện tích (fw/130)²..(fw/14)², bỏ vệt dài; bóng dầu giảm ≤50% dùng mặt nạ VÙNG mặt (đốm cháy trắng không mang màu da). Ảnh trắng đen: mặt nạ theo độ sáng, bỏ bước tông. YuNet sót mặt rất to -> dò lại ở 640px.
- **v1.2.0**: Ảnh studio nền trắng (high-key, `bright_bg` > 30%): đo sáng chỉ theo mặt, Ex ≥ −0.25, Hi ≥ −20, Wh 0 — trước đó nền trắng bị coi là "cháy" -> −0.6 EV, Hi −60 -> nền xám, ảnh bệt. Tỉ lệ cơ thể theo khung mặt YuNet (h): cằm ~1, tay chắp ở eo 2.5–3.4, giữa đùi 3.8–4.3, gối ~5, chân ~6.5 (đo trên ảnh tốt nghiệp). Mảng vàng trên má do đèn nằm NGOÀI mặt nạ màu da YCrCb -> cân bằng phải dùng vùng mặt (điểm mốc), chỉ xoay hue (giữ chroma) để không mất khối.
- **Ảnh đầu vào không chỉ có JPG**: bộ ảnh tốt nghiệp có PNG (ảnh nộp online, ~1100×1400, có cái nền trong suốt RGBA). v1.2.1 nhận JPG/PNG/TIFF/WebP, ghép nền trong suốt lên trắng (`filter.to_rgb`, JSX flatten khi không phải background layer). Luôn log số ảnh tìm thấy theo loại + file bị bỏ qua -> chủ dự án đối chiếu được.
- **v2.0.0 — cân bằng khép kín** (`tune.finish`): sau Photoshop đo lại sáng mặt chủ thể + điểm trắng trên ảnh ĐÃ chỉnh, bù phần lệch bằng LUT: đường cong vùng trung (parabol t(1−t), giữ điểm đen/trắng) + hệ số kênh cho cân trắng; giới hạn ±10 L* (±16 khi không có Photoshop), lặp tối đa 3 lần. Đo trên 18 ảnh: bộ sự kiện sáng mặt 58–73 -> 62–66; studio vàng 58–60 -> 62–63. Ảnh nền trắng (high-key): đích = giữ sáng mặt hiện có trong khoảng Lface+6..+14 (không kéo tối).
- **Crop phải NHẸ TAY**: bản cũ cho phép thu khung tới 45–52% -> cắt mất người quay phim, băng rôn, chân ("crop lụi"). v2.0: khung >= 80% ảnh, phạt thu khung 12×(1−s), ưu tiên tỉ lệ chuẩn gần khung gốc nhất, phạt khoảng trống trên đầu/cân giữa CHỈ khi mặt to (chân dung); người nhỏ giữa bối cảnh thì giữ bối cảnh (5W1H).
- **Tỉ lệ tuyệt đối**: khung crop = a·k × b·k pixel nguyên (`crop.pixel_rect`, JSX `P.ra/P.rb`) -> 4:3 ra đúng 5544×4158, không còn 2560×1919.
- **Photoshop khởi động nguội** trả `Server execution failed` (WinError -2146959355) trong 15–40 giây đầu -> bản cũ âm thầm bỏ chỉnh màu. `ps.connect` thử lại 4 lần × 8 giây.
- Ảnh thật của chủ dự án tới **60MP (9504×6336, _DSC)**: retouch mặt to tính trên bản ~900px rồi CỘNG phần thay đổi lên pixel gốc (nhanh, giữ 100% vân da); tông da tính bản 1400px, áp theo dải 512 dòng; dò mặt trên bản <= 2560px. Tốc độ: ~8–11 giây/ảnh 26MP, ~25–60 giây/ảnh 60MP (đủ 3 module).
- **Cập nhật từ xa không cần `gh`/Release**: `raw.githubusercontent.com/KietDes/PhotoTK/main/1_Setup_Training/version.json` + `codeload.github.com/.../zip/refs/tags/vX.Y.Z`. `git push` chạy được bằng Git Credential Manager dù `gh` chưa đăng nhập. Máy còn bản 1.x (chỉ nhìn Releases) phải cài lại 1 lần bằng bộ cài.
- Tham khảo mạng 23-12 (SLR Lounge, DPS, Fstoppers, Capture One, Adobe): chuẩn hóa WB/phơi sáng theo nhóm ánh sáng trước rồi mới áp look; không cắt ở khớp (cổ, khuỷu, cổ tay, gối, mắt cá), cắt được ở giữa ngực/giữa đùi; không có chuẩn L* da được công bố cho ảnh (đo da mặt Hàn: L* 61–67) -> giữ đích 62 của dự án; bệt da chủ yếu do bán kính làm mịn quá lớn; giao ảnh: không thu nhỏ, chất lượng cao, sRGB.
- Da trong data_learn_2 vốn hồng tím (a*≈23, b*≈1) → kéo b* da cao sẽ gây ám vàng.
- Dò nhắm mắt: Haar sai nhiều → dùng MediaPipe Face Landmarker (blendshape eyeBlink); mặt bằng YuNet.
- Retouch an toàn: mask theo 478 điểm mốc (trừ mắt, mày, môi, viền) ∩ màu da YCrCb (loại tóc mái); mặt < 60px bỏ qua.
- Google Cloud Console bắt buộc **xác minh 2 bước (2SV)** từ 20-10-2026 — tài khoản chưa bật sẽ bị chặn.
- Gmail/Drive OAuth: nếu tài khoản Workspace → chọn loại "Internal" (token không hết hạn 7 ngày như chế độ Testing).
- Exif ngày giờ máy ảnh có thể sai (data_learn_1 ghi 2019) → ngày sự kiện nhập tay, mặc định hôm nay.
- Đường dẫn quan trọng:
  - Python dev: `C:\Users\Admin\AppData\Local\Programs\Python\Python312`
  - GitHub CLI: `C:\Program Files\GitHub CLI\gh.exe`
  - Dữ liệu học (ngoài git): `1_Setup_Training/Data_Training/` (data_learn_1 342 ảnh, data_learn_2 86 ảnh, `6 Preset_hình mẫu tham khảo` 8 ảnh, brand manual LHU)
  - App đã cài: `%USERPROFILE%\PhotoTK` (runtime/, app/phototk, models/, config.json, style.json, settings.json, feedback/, google/, reports/)

- Da "hồng quá" (v2.0.0): tông đích cũ (a*14, b*5) có góc màu ~20°, trong khi da tự nhiên 42–62° (b* ≈ a*). Ảnh Canon ngoài trời gốc đã ám xanh-tím (da a* 22–26, b* 0–10). Cách đúng: cân trắng về trung tính, lớp màu chỉ trên da, có chặn góc màu (`hue_min`).
- Tỉ lệ khung hẹp hơn (3:4 -> 9:16) cắt 25% ảnh dù "s=1": phải phạt theo DIỆN TÍCH còn lại, không chỉ theo hệ số thu.
- Hướng mặt = (mũi − giữa hai mắt)/khoảng cách mắt từ YuNet; chỉ tin với mặt >= 5% bề ngang; mặt nhỏ cho số nhiễu.
- Máy chủ dự án hay chạy việc nặng khác song song (RAM còn ~1GB) -> thời gian đo dao động 2–5 lần; đừng kết luận chậm do mã khi chưa xem RAM.
- **Dựng video hướng dẫn (23-12)**: chụp RIÊNG cửa sổ app bằng `PrintWindow(hwnd, dc, 2)` (ctypes) — không dính cửa sổ khác, nhưng cửa sổ phải đang hiện trên màn hình (đặt ngoài màn hình thì widget ttk ra trắng). Giọng đọc tiếng Việt miễn phí, offline: giọng Windows `Microsoft An` (vi-VN) gọi qua WinRT `Windows.Media.SpeechSynthesis` trong PowerShell (System.Speech không thấy giọng này). Ghép khung hình PIL → ffmpeg (đã có sẵn trên máy, winget Gyan.FFmpeg). Gọi `pipeline.run` từ script riêng phải có `if __name__ == "__main__":` (ProcessPool trên Windows).
- `build_app.py` dọn mọi file lạ trong `TKUP_Photo_Share`; file cần giữ phải nằm trong danh sách `keep` (đã thêm `GUIDE_VIDEO`).

## 5. Công cụ / script
| Việc | Lệnh / file |
|---|---|
| Chạy dev | `cd 1_Setup_Training` → `python -m phototk` (PYTHONPATH=src) |
| Chạy 1 thư mục (CLI) | `PYTHONPATH=src python -m phototk.pipeline IN OUT "Tên" [dd-mm-yyyy] [filter=false keep=30 color=true crop=true retouch=true fmt=jpg size=0 style=su_kien]` |
| Đo độ đều + contact sheet | `python tools/measure.py OUT sheet.jpg IN` |
| Build bộ cài | `1_Setup_Training/SETUP.bat` (= `python tools/build_app.py`, `--full` làm lại runtime) → `TKUP_Photo_Share/PhotoTK_Setup_vX.zip` + `1_Setup_Training/version.json` |
| Phát hành | build → `git commit` → `git tag vX.Y.Z` → `git push origin main --tags` (app các máy tự thấy qua version.json) |
| Cài trên máy người dùng | giải nén Setup zip → `Cai dat PhotoTK.bat`; gỡ: `Go cai dat PhotoTK.bat` |
| Sao lưu bộ não | `python BO_NAO/sao_luu_bo_nao.py` → xuất chat ra `BO_NAO/LICH_SU_CHAT/` + chép sang `C:\BO_NAO_BACKUP\4. Tool Chỉnh Hình\` |

Module chính (`1_Setup_Training/src/phototk/`): `__init__` (VERSION, cấu hình, OPTIONS), `pipeline` (điều phối `run`, tạm dừng/hủy), `filter` (phân tích + lọc), `tune` (màu, cân bằng khép kín, góc nghiêng), `crop` (bố cục, tỉ lệ), `ps` (Photoshop COM/JSX), `faces` (YuNet + MediaPipe), `retouch` (da), `edit` (bước 2), `gdrive` (Drive + Gmail), `app` (giao diện), `updater` (cập nhật từ GitHub Releases), `install` (lối tắt + kiểm tra Photoshop/Drive).

## 6. Bảng tiến độ
| Việc | Trạng thái |
|---|---|
| v0.1 UI + lọc offline + báo cáo + feedback | ✅ 14-12-2026 |
| v0.2 Photoshop + crop + JPG nhẹ + cấu trúc 2 thư mục + sửa SAC | ✅ 18-12-2026 |
| v0.3 Drive link + Gmail (mã xong) | ✅ mã / ⏳ chưa thử thật (thiếu credentials.json) |
| v0.4 lọc YuNet + MediaPipe, màu histogram, retouch, giao diện TKUP | ✅ 18-12-2026 |
| v1.0 retouch theo điểm mốc, crop bố cục, mail mặc định, bộ cài + cập nhật từ xa | ✅ mã + tag v1.0.0 đã push |
| Cài GitHub CLI | ✅ (winget) |
| Chủ dự án đăng nhập GitHub CLI (`gh auth login --web`) | ⏳ chờ chủ dự án |
| GitHub Release v1.0.0 đính kèm 2 zip | ⏳ sau khi đăng nhập gh |
| Bật xác minh 2 bước tài khoản Google | ⏳ chờ chủ dự án |
| Google Cloud project + Drive/Gmail API + OAuth client → `credentials.json` | ⏳ sau 2SV (Claude làm trong Browser) |
| Thử gửi link Drive + mail thật | ⏳ |
| Cài v1.0 thật trên máy chủ dự án (tắt app v0.4 cũ trước) | ⏳ |
| Dọn `TKUP_Photo_Share`: đã xóa runtime/ + zip v1.0.0; thư mục `PhotoTK_Setup_v1.0.0` bị khóa (Access denied) | ⏳ chủ dự án xóa tay |
| v1.1 sửa chất lượng (cháy/trắng/ám màu/nghiêng/người đi ngang/bố cục) + 2 chế độ (đủ N ảnh, chỉnh hết) | ✅ mã + thử 28 ảnh / ⏳ chủ dự án duyệt contact sheet |
| Đổi tên `2_PhotoTK_App` -> `TKUP_Photo_Share` | ✅ |
| Build bộ cài v1.1.0 (TKUP_Photo_Share) + cài đè vào %USERPROFILE%\PhotoTK | ✅ 18-12 |
| GitHub Release v1.1.0 | ⏳ sau khi duyệt ảnh + đăng nhập gh |
| v1.1.1 retouch sạch mà thật (giữ vân da, xóa mụn đỏ, bớt bóng dầu, ảnh trắng đen) | ✅ mã + build / ⏳ chủ dự án duyệt, cài (tắt app trước) |
| v1.2.0 crop vừa người + màu high-key + nét + trắng răng + cân màu mặt + chế độ chỉ retouch | ✅ mã + thử 17 ảnh + đã cài vào %USERPROFILE%\PhotoTK / ⏳ chủ dự án duyệt |
| v1.2.1 nhận PNG/TIFF/WebP (hết sót 37/242 ảnh) + nút Dừng; 2 feedback đánh dấu done | ✅ mã + thử 8 ảnh (5 PNG) qua Photoshop + thử Dừng + đã cài vào máy |
| **v2.0.0** module tích chọn + cân bằng khép kín + giữ nguyên pixel + JPG/PNG + tạm dừng/hủy + nhật ký + tự cập nhật | ✅ 23-12: thử 18 ảnh (26–60MP) qua Photoshop + 5 tổ hợp module + giao diện; đã cài lên máy bằng chính bộ cài; commit + tag v2.0.0 đã push; thử tự cập nhật từ GitHub đạt |
| Mở công khai thư mục Drive `TKUP_Photo_Share` (Share > Anyone with the link) — link: https://drive.google.com/drive/folders/1HXfuPshfIeI3BFaBc_IgVFREOtFz553A | ⏳ chờ chủ dự án bấm (Claude không đăng nhập Google thay được) |
| **v2.1.0** crop có bố cục + lớp màu tự điều tiết + chỉnh mẫu + chọn nơi xuất | ✅ 23-12: thử 18 ảnh qua Photoshop, chạy giao diện thật có cửa sổ chỉnh mẫu; cài máy bằng chính bộ cài; commit + tag v2.1.0 |
| Chủ dự án duyệt bằng mắt v2.1.0 (bố cục crop, màu da, thanh chỉnh mẫu) trên bộ ảnh thật | ⏳ |
| Video hướng dẫn 2 phút `TKUP_Photo_Share/HUONG_DAN_video.mp4` (1080p, giọng đọc tiếng Việt + phụ đề), HUONG_DAN.txt chỉ tới video, build giữ lại file này | ✅ 23-12 / ⏳ chủ dự án xem duyệt; giao diện đổi nhiều thì dựng lại |
| Ý tưởng sau: phân loại cảnh 5W1H (CLIP offline), dò logo (ORB), tăng tốc Photoshop | 💡 |

## 7. Nhật ký thay đổi
- **14-12-2026** — Chốt PROMPT.md, khảo sát dữ liệu (428 JPG Canon EOS RP). Build v0.1.0.
- **18-12-2026 (phiên 1)** — Cấu trúc 1_Setup_Training / 2_PhotoTK_App; tìm ra nguyên nhân SAC chặn; v0.2.0 (Photoshop, crop, JPG). Tham khảo Magimir: lấy ý tưởng color matching / batch sync.
- **18-12-2026 (phiên 2)** — Feedback: ảnh chảy, ám vàng, lọc rác, crop cắt đầu, muốn da mịn trắng hồng, giao diện TKUP → v0.3.0 (Drive/Gmail) + v0.4.0 (lọc YuNet/MediaPipe, histogram, retouch Gaussian, UI mới). 86 ảnh → 34.
- **18-12-2026 (phiên 3)** — Feedback: retouch biến dạng mặt, da trắng hồng vừa phải, crop theo bố cục, mail mặc định kiet.nt@share4happy.com, bộ cài 1 file + cập nhật từ xa, không dữ liệu thừa → **v1.0.0** (86 ảnh → 33, 137 giây). Tag v1.0.0 đã push. Chốt: không làm .exe (SAC). Cài GitHub CLI. Google Cloud bị chặn do chưa bật 2SV.
- **18-12-2026 (phiên 3, cuối)** — Lập thư mục **BO_NAO/** (file này + LICH_SU_CHAT + script sao lưu sang `C:\BO_NAO_BACKUP`). `docs/BRAIN.md` giữ làm nhật ký kỹ thuật cũ; từ nay ghi vào BO_NAO.md.

- **18-12-2026 (phiên 4)** — Feedback 14 ảnh lễ ký kết (méo, cháy, trắng, người đi ngang, không bố cục, vàng, xanh; lọc/chỉnh chưa đều) + 4 ảnh mẫu tone trắng hồng. Tìm ra lỗi đo sáng mặt (gồm khán giả) và cân trắng đo nhầm tường gỗ. Làm **v1.1.0**: chỉnh nhẹ tay + đồng đều theo cảnh, cân trắng điểm trắng+da, da trắng hồng theo mẫu (mặt+cổ+tay), xoay theo cạnh đứng, loại người đi ngang/vật che, crop không cắt ngang người, 3 chế độ (lọc tự động / đủ N ảnh / chỉnh hết), config chỉ ghi đè. Đổi `2_PhotoTK_App` -> `TKUP_Photo_Share`. Chờ chủ dự án duyệt + xác nhận danh sách xóa.

- **18-12-2026 (phiên 4, tiếp)** — Chủ dự án mở app vẫn thấy v1.0.0 (do chưa build lại). Build v1.1.0 vào TKUP_Photo_Share (tự xóa runtime/ + zip cũ), cài đè vào %USERPROFILE%\PhotoTK (giữ settings/feedback), kiểm tra app báo v1.1.0. Chủ dự án chốt: chỉ giữ bản mới nhất. Bài học: **sửa mã xong phải chạy build + cài lại** thì app trên máy mới đổi.

- **18-12-2026 (phiên 4, tiếp 2)** — Chủ dự án báo ảnh nhóm bị vệt sọc giữa mặt + da loang ("chỉnh như này chết rồi"), yêu cầu sửa không tăng version, và thêm kiểu chỉnh theo dạng ảnh. Sửa mặt nạ da (mềm, không mép), thêm 6 kiểu chỉnh (tìm hiểu hướng dẫn Fstoppers/SLR Lounge/Adobe/DPS: flash -> ghìm highlight + ấm da; đêm -> giữ mood + khử nhiễu; film -> nâng đen + split tone + hạt). Thử 6 ảnh × 6 kiểu, soi cận mặt ảnh nhóm: hết vệt. Build lại v1.1.0 + cài lại.

- **18-12-2026 (phiên 5)** — Chủ dự án gửi 7 ảnh chân dung studio: retouch cần thật, sạch, không mịn quá, không để mụn. Soi cận: bản cũ làm da bệt/nhựa, sót mụn đỏ, không nhận mặt ảnh cận, bỏ qua ảnh trắng đen. Viết lại `_clean_skin` (3 dải tần + mụn tối/đỏ + dịu đỏ + bớt bóng dầu), sửa dò mặt to, hỗ trợ ảnh trắng đen. Thử 7 ảnh + ảnh nhóm IMG_9414 (8 mặt): không vệt/loang. **v1.1.1**, build (app đang chạy nên chưa cài đè).

- **19-12-2026 (phiên 6)** — Chủ dự án gửi 3 ảnh tốt nghiệp (Test 8, kiểu Beauty, 101 ảnh): crop nhỏ, cắt người, màu bệt, mặt lệch tone do đèn, cần trắng răng, ảnh mờ; thêm chế độ chỉ retouch. Tìm ra: nền trắng bị coi là cháy (Ex −0.6, Hi −60), crop đặt mắt ở 1/3 nên thừa đầu, thang thân người sai, JPEG 4:2:0 q84 không làm nét đầu ra, Beauty tương phản/độ rõ âm. Sửa hết -> **v1.2.0**; thử 17 ảnh qua Photoshop (118 giây), so cũ/mới. Chủ dự án duyệt cài: chép gói cập nhật v1.2.0 (cách của nút Cập nhật, thư viện không đổi) vào %USERPROFILE%\PhotoTK, app báo v1.2.0, giữ settings.

- **21-12-2026 (phiên 7)** — 2 feedback trong app: chỉnh 242 tấm chỉ ra 205; thêm nút dừng. Báo cáo cho thấy app chỉ TÌM THẤY 205 ảnh (đã chỉnh đủ 205): 37 file PNG bị bỏ vì chỉ đọc .jpg. Sửa -> **v1.2.1** (nhận PNG/TIFF/WebP, nền trong suốt -> trắng, log số file, chống ghi đè trùng tên, nút ■ DỪNG). Thử 8 ảnh (5 PNG, 3 RGBA) + thử dừng sau 2 ảnh. Feedback đánh dấu done. Chủ dự án tắt app -> đã cài v1.2.1 vào %USERPROFILE%\PhotoTK (giữ settings/feedback).

- **23-12-2026 (phiên 8)** — Chủ dự án: tool chưa thân thiện/hiệu quả/chính xác; chế độ trùng lặp -> mỗi tính năng 1 module tích chọn, tự nhập % giữ; cân bằng sáng trước rồi mới lớp màu (hết "cái sáng cái tối"); crop đúng tỉ lệ, có bố cục, không kéo dãn, không cắt đầu đuôi; giữ nguyên chất lượng/pixel (bản cũ ra mờ bệt); giới hạn 5000; JPG/PNG; hủy/dừng; nhật ký từng dòng; đóng gói chắc chắn; cài lên máy + link Drive; từ nay sau mỗi phiên: lưu bộ não + cài máy + cập nhật thư mục gửi đi/báo các máy. Làm **v2.0.0** (xem CHANGELOG). Đo mốc bản cũ trên 18 ảnh: sáng mặt bộ sự kiện 58–73, crop cắt mất người/băng rôn; bản mới 62–66, crop >= 80% khung. Phát hiện lỗi ngầm: Photoshop khởi động chậm -> app cũ âm thầm bỏ chỉnh màu (đã sửa). Còn sót sau phiên: `gh` chưa đăng nhập (không cần nữa), Google OAuth chưa làm (gửi mail chưa thử thật), thư mục Drive chờ chủ dự án mở công khai; có lệch nhỏ chưa xử lý: ảnh 9:16/16:9 chỉ được chọn khi rõ ràng tốt hơn.

- **23-12-2026 (phiên 9)** — Chủ dự án: crop chưa có bố cục, cắt xiên; màu chưa hài hòa, tone hồng tấm nào cũng hồng; muốn chỉnh mẫu bằng thanh kéo trên 5 ảnh khó (tùy chọn); muốn chọn nơi xuất offline/Drive. Làm **v2.1.0**: `crop.scene` + chọn bố cục theo ảnh + `safe_angle`; `look.py` (lớp màu da tự điều tiết, thanh kéo, chọn mẫu, nội suy); `tuner.py`; tông da đích về dải tự nhiên, cân trắng trung tính; radio nơi xuất. Thử 18 ảnh qua Photoshop + chạy giao diện thật với cửa sổ chỉnh mẫu (tự động kéo thanh, áp cho cả lô). CHƯA được chủ dự án duyệt bằng mắt; cửa sổ chỉnh mẫu chưa có ảnh chụp kiểm tra bố trí.

- **23-12-2026 (phiên 10)** — Chủ dự án yêu cầu video ~2 phút hướng dẫn dùng tool, lưu trong thư mục share cạnh tài liệu. Làm `TKUP_Photo_Share/HUONG_DAN_video.mp4` (1 phút 46, 1920×1080): tiêu đề → cài đặt 3 bước → 3 bước trong tab Chạy (phóng to + tô sáng trên ảnh chụp cửa sổ app thật) → chỉnh mẫu → RUN/tạm dừng/hủy → ảnh trước/sau (IMG_9392, IMG_9394 chạy thật qua Photoshop) → cập nhật + feedback. Giọng đọc Microsoft An + phụ đề. Thêm dòng chỉ tới video trong HUONG_DAN.txt; `build_app.py` giữ video khi dọn thư mục. Không đổi mã app nên không tăng version, không build/cài lại. Script dựng video chỉ nằm ở thư mục tạm của phiên (chưa đưa vào repo). Ghi nhận: ở cửa sổ 1180×760 (màn 1080p, 125%) dòng "Gửi thêm tới" của thẻ 3 bị khuất dưới đáy — chưa sửa.

- **24-12-2026 (phiên 11)** — Chủ dự án yêu cầu đổi tên thư mục dự án trên Drive từ `4. PhotoTK` thành `4. Tool Chỉnh Hình` (để tên hiện trên Claude khớp). Sửa đường dẫn trong CLAUDE.md, BO_NAO.md, PROMPT.md; bộ nhớ Claude + bản sao lưu `C:\BO_NAO_BACKUP\` chuyển theo tên mới (script sao lưu tự lấy tên thư mục). Tên app, repo GitHub, `%USERPROFILE%\PhotoTK`, `TKUP_Photo_Share` KHÔNG đổi. Không đổi mã app nên không tăng version, không build/cài lại. Các phiên chat cũ vẫn nằm dưới tên thư mục cũ trong `~/.claude/projects/G--My-Drive-000BOSUA-4--PhotoTK`.

## 8. Câu lệnh mẫu cho chủ dự án
- Mở phiên mới: **"Đọc BO_NAO/BO_NAO.md rồi kiểm tra thư mục, tóm tắt cho tôi đang làm tới đâu."**
- Cuối phiên: **"Cập nhật bộ não."**
- Sửa theo góp ý: **"Cải tiến"** (Claude đọc feedback.json → sửa → tăng version → phát hành).
- Phát hành: **"Ra bản mới và đẩy lên GitHub Release."**
- Thử trên ảnh mẫu: **"Chạy thử 14 ảnh data_learn_2 và cho tôi xem contact sheet trước/sau."**
- Đăng nhập GitHub CLI (bạn tự chạy trong PowerShell): `& 'C:\Program Files\GitHub CLI\gh.exe' auth login --web`
