import os, sys, json

VERSION = "1.0.0"
APP_NAME = f"PhotoTK v{VERSION}"

# Thư mục gốc: dev = 1_Setup_Training (src/phototk), bản đóng gói = 2_PhotoTK_App (app/phototk)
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
    "use_photoshop": True,
    "long_edge": 2560,        # cạnh dài ảnh xuất (px)
    "jpeg_quality": 84,       # chất lượng JPEG xuất (nhẹ mà nét)
    "edit_strength": 1.0,     # mức cân bằng sáng/màu (0..1)
    "skin_smooth": 0.65,      # mức làm mịn da (0..1)
    "skin_tone": 1.0,         # mức làm da trắng hồng (0..1)
    "mail_to": "kiet.nt@share4happy.com",   # luôn gửi link ảnh tới mail này
    "keep_reports": 5         # chỉ giữ báo cáo của 5 lần chạy gần nhất
}


def load_config():
    cfg = dict(DEFAULTS)
    p = os.path.join(ROOT, "config.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            cfg.update(json.load(f))
    return cfg
