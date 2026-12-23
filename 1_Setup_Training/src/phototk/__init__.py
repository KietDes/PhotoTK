import os, sys, json

VERSION = "2.1.0"
APP_NAME = f"PhotoTK v{VERSION}"

# Thư mục gốc: dev = 1_Setup_Training (src/phototk), bản đóng gói = TKUP_Photo_Share (app/phototk)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DEFAULTS = {
    "work_size": 1600,        # cạnh dài ảnh dùng để phân tích (px)
    "min_keep_ratio": 0.30,   # giữ tối thiểu 30% tổng số ảnh
    "max_keep_ratio": 0.45,   # giữ tối đa 45% (lọc sạch rác)
    "scene_ratio": 0.02,      # số ảnh toàn cảnh không có mặt rõ được giữ (tỉ lệ)
    "blur_rel": 0.45,         # độ nét < 45% trung vị cả lô -> mờ
    "blur_abs": 120.0,        # độ nét vùng nét nhất dưới mức này luôn là mờ
    "blink": 0.5,             # điểm nhắm mắt của mặt chính (MediaPipe) > ngưỡng -> loại
    "dup_hamming": 70,        # khác biệt dHash 256-bit <= ngưỡng -> cùng khung hình
    "dup_color": 6.0,         # khác biệt màu thu nhỏ (Lab) <= ngưỡng -> cùng khung hình
    "dup_seconds": 30,        # chỉ xét trùng khi chụp cách nhau <= n giây
    "burst_seconds": 12,      # chụp liên tiếp trong n giây: ngưỡng trùng nới rộng
    "burst_hamming": 120, "burst_color": 16.0,
    "too_dark": 22, "too_bright": 240,
    "dark": 70, "bright": 200,
    "clip_hi": 0.04,
    "cast": 14.0,
    "obstruct": 0.18,         # >= 18% khung bị khối nhòe che (người đi ngang/đầu sát máy) -> ảnh lỗi
    "obstruct_low": 0.35,     # hoặc >= 35% nửa dưới khung bị che
    "use_photoshop": True,
    "jpeg_quality": 93,       # chất lượng JPEG xuất (4:4:4; 93 = không thấy khác bản gốc, dung lượng hợp lý)
    "max_files": 5000,        # số ảnh tối đa mỗi lần chạy
    "edit_strength": 1.0,     # mức cân bằng sáng/màu (0..1)
    "style": "su_kien",       # kiểu chỉnh mặc định (styles.py)
    "skin_smooth": 0.65,      # hệ số mịn da (0.65 = đúng mức của kiểu chỉnh)
    "skin_tone": 0.85,        # hệ số tông da (0.85 = đúng mức của kiểu chỉnh)
    "mail_to": "kiet.nt@share4happy.com",   # luôn gửi link ảnh tới mail này
    "keep_reports": 5         # chỉ giữ báo cáo của 5 lần chạy gần nhất
}


def load_config():
    """Thông số mặc định theo phiên bản + phần ghi đè chủ động trong config.json ("override": {...}).
    config.json kiểu cũ (chép toàn bộ thông số của bản trước) bị bỏ qua, để bản cập nhật dùng thông số mới."""
    cfg = dict(DEFAULTS)
    p = os.path.join(ROOT, "config.json")
    try:
        with open(p, encoding="utf-8") as f:
            cfg.update(json.load(f).get("override", {}))
    except Exception:
        pass
    return cfg


# Các MODULE của một lần chạy — mỗi việc bật/tắt độc lập (giao diện là các ô tích).
OPTIONS = {
    "filter": True,      # lọc ảnh đẹp
    "keep": 30,          # giữ lại bao nhiêu...
    "keep_unit": "%",    # ..."%" tổng số ảnh, hoặc "ảnh" (số tấm)
    "color": True,       # cân bằng sáng + màu (Photoshop) rồi phủ lớp màu của kiểu chỉnh
    "crop": True,        # xoay thẳng + crop đúng tỉ lệ theo bố cục
    "retouch": True,     # retouch da, mụn, răng
    "sample": False,     # chỉnh mẫu: chủ dự án kéo thanh chỉnh 5 ảnh khó nhất trước, app áp cho cả lô
    "style": None,       # kiểu màu (styles.py); None = mặc định trong cấu hình
    "fmt": "jpg",        # định dạng xuất: "jpg" hoặc "png"
    "size": 0,           # cạnh dài ảnh xuất (px); 0 = GIỮ NGUYÊN số pixel của ảnh
}
SIZES = [(0, "Giữ nguyên pixel gốc (nét nhất)"), (4000, "4000 px (vừa)"), (2560, "2560 px (nhẹ, gửi nhanh)")]


def options(**kw):
    """OPTIONS mặc định + phần ghi đè, đã kiểm tra hợp lệ (sai thì báo lỗi rõ ràng bằng tiếng Việt)."""
    unknown = set(kw) - set(OPTIONS)
    if unknown:
        raise ValueError("Tùy chọn không hợp lệ: " + ", ".join(sorted(unknown)))
    o = {**OPTIONS, **kw}
    o["fmt"] = str(o["fmt"]).lower().replace("jpeg", "jpg")
    if o["fmt"] not in ("jpg", "png"):
        raise ValueError("Định dạng xuất phải là JPG hoặc PNG.")
    o["size"] = int(o["size"] or 0)
    if o["size"] and o["size"] < 500:
        raise ValueError("Cạnh dài ảnh xuất phải từ 500 px trở lên (hoặc 0 = giữ nguyên).")
    if o["filter"]:
        try:
            o["keep"] = float(str(o["keep"]).replace(",", ".").replace("%", ""))
        except ValueError:
            raise ValueError("Số ảnh giữ lại phải là một con số.")
        if o["keep_unit"] not in ("%", "ảnh"):
            raise ValueError("Đơn vị giữ lại phải là % hoặc ảnh.")
        if o["keep"] <= 0 or (o["keep_unit"] == "%" and o["keep"] > 100):
            raise ValueError("Tỉ lệ giữ lại phải trong khoảng 1–100%." if o["keep_unit"] == "%"
                             else "Số ảnh giữ lại phải lớn hơn 0.")
    else:   # không lọc: ô "giữ lại" không dùng tới -> luôn là số hợp lệ để lưu cài đặt
        try:
            o["keep"] = float(str(o["keep"]).replace(",", ".").replace("%", ""))
        except ValueError:
            o["keep"] = float(OPTIONS["keep"])
        if o["keep_unit"] not in ("%", "ảnh"):
            o["keep_unit"] = "%"
    return o
