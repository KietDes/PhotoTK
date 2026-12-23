"""6 kiểu chỉnh ảnh. Mỗi kiểu là một bộ thông số riêng cho: đo sáng/cân màu (Camera Raw), retouch da,
hậu kỳ (film) và ngưỡng lọc. Nguyên tắc chung (tham khảo hướng dẫn Lightroom của Fstoppers, SLR Lounge,
Adobe, Digital Photography School): sửa cân trắng + sáng trước, sau đó mới tới da; luôn nhẹ tay.

Đơn vị: Lface/Lmed = L* (0..100) đích; temp_bias/tint_bias = nấc Camera Raw cộng thêm;
wb = mức sửa ám màu (0..1); skin = (L*, a*, b*) đích của da — nằm trong dải màu da tự nhiên (b* xấp xỉ a*,
góc màu 42–62°; riêng Beauty cho phép hồng hơn: hue_min 36°); max_dl = mức làm sáng da tối đa; tone = độ đậm lớp màu da."""

STYLES = {
    "su_kien": {
        "label": "Sự kiện (không flash) — tự nhiên",
        # Ánh sáng phòng/ngoài trời: giữ màu thật, mặt sáng vừa, da tự nhiên hơi hồng
        "Lface": 62, "Lmed": 50, "ev_up": 0.7, "ev_dn": -0.6, "wb": 1.0, "wb_dead": 2.0,
        "temp_bias": 0, "tint_bias": 0, "Cr12": 5, "Cl12": 5, "vibr_max": 8, "Shrp": 30, "nr": 1.0,
        "hi_extra": 0, "sh_base": 0, "skin": (72, 13, 13), "max_dl": 4, "max_db": 3,
        "smooth": 0.5, "tone": 0.6, "film": None, "filter": {},
    },
    "su_kien_flash": {
        "label": "Sự kiện có flash",
        # Flash: mặt sáng/bóng, nền tối dần, da hay bị nhợt và lạnh -> ghìm vùng sáng (trán, mũi),
        # mở nhẹ nền tối, trả lại chút ấm cho da, không đẩy phơi sáng
        "Lface": 62, "Lmed": 44, "ev_up": 0.3, "ev_dn": -0.7, "wb": 1.0, "wb_dead": 2.0,
        "temp_bias": 4, "tint_bias": 0, "Cr12": 0, "Cl12": 0, "vibr_max": 10, "Shrp": 30, "nr": 1.0,
        "hi_extra": -25, "sh_base": 15, "skin": (70, 13, 14), "max_dl": 3, "max_db": 2,
        "smooth": 0.5, "tone": 0.5, "film": None, "filter": {},
    },
    "buoi_toi": {
        "label": "Chụp buổi tối / thiếu sáng",
        # Giữ không khí đêm (không biến thành ban ngày), giữ một phần ánh vàng đèn, khử nhiễu mạnh hơn,
        # mài nét nhẹ (tránh làm nổi hạt), nới ngưỡng lọc mờ/tối
        "Lface": 55, "Lmed": 34, "ev_up": 0.6, "ev_dn": -0.4, "wb": 0.5, "wb_dead": 4.0,
        "temp_bias": 0, "tint_bias": 0, "Cr12": 5, "Cl12": 0, "vibr_max": 6, "Shrp": 20, "nr": 2.5,
        "hi_extra": -15, "sh_base": 10, "skin": (66, 14, 16), "max_dl": 3, "max_db": 2,
        "smooth": 0.45, "tone": 0.4, "film": None,
        "filter": {"blur_rel": 0.35, "blur_abs": 80.0, "too_dark": 12, "dark": 45},
    },
    "studio": {
        "label": "Chụp studio",
        # Ánh sáng kiểm soát: cân trắng chuẩn tuyệt đối, nền sáng sạch, da sáng đều, nét cao, ít nhiễu
        "Lface": 68, "Lmed": 62, "ev_up": 0.7, "ev_dn": -0.7, "wb": 1.0, "wb_dead": 1.0,
        "temp_bias": 0, "tint_bias": 0, "Cr12": 10, "Cl12": 5, "vibr_max": 6, "Shrp": 40, "nr": 0.5,
        "hi_extra": -10, "sh_base": 5, "skin": (76, 12, 12), "max_dl": 6, "max_db": 4,
        "smooth": 0.7, "tone": 0.8, "film": None, "filter": {},
    },
    "film": {
        "label": "Màu film",
        # Màu film: đen bạc nhẹ (nâng điểm đen), vùng sáng mềm, bão hòa thấp, tông ấm,
        # bóng đổ hơi xanh ngọc - vùng sáng hơi cam (split toning), hạt film mịn
        "Lface": 60, "Lmed": 48, "ev_up": 0.6, "ev_dn": -0.6, "wb": 0.8, "wb_dead": 3.0,
        "temp_bias": 6, "tint_bias": 2, "Cr12": -5, "Cl12": 0, "vibr_max": 0, "Shrp": 20, "nr": 1.0,
        "hi_extra": -15, "sh_base": 5, "skin": (68, 13, 15), "max_dl": 2, "max_db": 1,
        "smooth": 0.4, "tone": 0.3,
        "film": {"fade": 0.07, "soft_hi": 0.05, "sat": 0.85, "shadow_ab": (-1.5, -4.0),
                 "high_ab": (1.5, 5.0), "grain": 3.5},
        "filter": {},
    },
    "beauty": {
        "label": "Beauty — da sáng hồng nhẹ",
        # Da sáng, hồng VỪA PHẢI (góc màu da ~37°, không ngả tím), nền sáng trong, tương phản thấp, da mịn.
        # Lớp hồng chỉ đổ lên DA và tự giảm khi da đã hồng sẵn; vùng trắng/nền giữ trung tính (không ám hồng cả ảnh).
        "Lface": 70, "Lmed": 62, "ev_up": 0.7, "ev_dn": -0.6, "wb": 1.0, "wb_dead": 1.5,
        "temp_bias": 0, "tint_bias": 0, "Cr12": 5, "Cl12": 0, "vibr_max": 4, "Shrp": 30, "nr": 1.0,
        "hi_extra": -10, "sh_base": 10, "skin": (78, 14, 10.5), "hue_min": 36, "max_dl": 4, "max_db": 3,
        "smooth": 0.85, "tone": 1.0, "film": None, "filter": {},
    },
}

DEFAULT = "su_kien"


def get(key):
    return STYLES.get(key) or STYLES[DEFAULT]


def labels():
    return [(k, v["label"]) for k, v in STYLES.items()]
