import os, sys, json

VERSION = "0.2.0"
APP_NAME = f"PhotoTK v{VERSION}"

# Thư mục gốc: dev = 1_Setup_Training (src/phototk), bản đóng gói = 2_PhotoTK_App (app/phototk)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DEFAULTS = {
    "work_size": 1600,        # cạnh dài ảnh dùng để phân tích (px)
    "min_keep_ratio": 0.30,   # giữ tối thiểu 30% tổng số ảnh
    "blur_pct": 0.12,         # 12% ảnh kém nét nhất trong lô bị xem là mờ
    "blur_abs": 120.0,        # độ nét tuyệt đối dưới mức này luôn là mờ
    "dup_hamming": 10,        # khác biệt dHash <= ngưỡng -> cùng khung hình
    "dup_seconds": 8,         # chụp cách nhau <= n giây mới xét trùng
    "too_dark": 22, "too_bright": 240,   # ngoài khoảng này: không cứu được
    "dark": 70, "bright": 200,           # ngoài khoảng này: cần chỉnh sáng
    "clip_hi": 0.04,          # tỉ lệ điểm cháy sáng cần chỉnh
    "cast": 14.0,             # độ ám màu (Lab) cần chỉnh
    "use_photoshop": True,
    "long_edge": 2560,        # cạnh dài ảnh xuất (px)
    "jpeg_quality": 84,       # chất lượng JPEG xuất (nhẹ mà nét)
    "edit_strength": 0.85     # mức kéo ảnh về gu mẫu (0..1)
}


def load_config():
    cfg = dict(DEFAULTS)
    p = os.path.join(ROOT, "config.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            cfg.update(json.load(f))
    return cfg
