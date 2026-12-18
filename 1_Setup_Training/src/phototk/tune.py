"""Đo màu/sáng, học gu từ ảnh mẫu, tính thông số chỉnh và khung crop cho từng ảnh."""
import os, json, math
import numpy as np, cv2

from . import ROOT

STYLE_FILE = os.path.join(ROOT, "style.json")
# Hệ số đổi từ chênh lệch đo được -> thanh trượt Camera Raw (hiệu chỉnh trên Photoshop 2022)
K = {"ev": 1.25, "temp": 4.0, "tint": 5.0, "vib": 12.0}  # đo 18-12-2026: +1EV≈+17L, Temp+1≈+0.25b, Tint+1≈+0.2a, Vibr+1≈+0.065 chroma


def stats(rgb, faces=()):
    """Thống kê Lab trên ảnh RGB uint8: độ sáng (L 0..100), màu trung tính (a,b), độ bão hòa."""
    h, w = rgb.shape[:2]
    small = cv2.resize(rgb, (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(small, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
    L, a, b = lab[:, 0] * 100 / 255, lab[:, 1] - 128, lab[:, 2] - 128
    ch = np.hypot(a, b)
    m = (ch < 18) & (L > 25) & (L < 92)      # vùng gần trung tính để đo cân bằng trắng
    if m.sum() < 200:
        m = L >= 0
    s = {"Lmed": float(np.median(L)), "Lp5": float(np.percentile(L, 5)), "Lp95": float(np.percentile(L, 95)),
         "a": float(np.median(a[m])), "b": float(np.median(b[m])), "chroma": float(ch.mean()),
         "clip": float((L > 98).mean())}
    fl = []
    for x, y, fw, fh in faces:   # khuôn mặt (tọa độ chuẩn hóa 0..1)
        roi = rgb[int(y * h):int((y + fh) * h), int(x * w):int((x + fw) * w)]
        if roi.size:
            fl.append(float(np.median(cv2.cvtColor(roi, cv2.COLOR_RGB2LAB)[:, :, 0])) * 100 / 255)
    if fl:
        s["Lface"] = float(np.median(fl))
    return s


def tilt(gray):
    """Góc nghiêng (độ, + = nghiêng theo chiều kim đồng hồ) từ các đường gần ngang/dọc; 0 nếu không chắc."""
    H, W = gray.shape
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 60, 160)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 720, 80, minLineLength=W // 8, maxLineGap=8)
    if lines is None:
        return 0.0
    ang, wts = [], []
    for x1, y1, x2, y2 in lines[:, 0]:
        a = math.degrees(math.atan2(y2 - y1, x2 - x1))
        a = (a + 90) % 180 - 90                      # về -90..90
        d = a if abs(a) < 45 else (a - 90 if a > 0 else a + 90)   # đường dọc -> độ lệch so với 90°
        if abs(d) < 5:
            ang.append(d)
            wts.append(math.hypot(x2 - x1, y2 - y1))
    if len(ang) < 6:
        return 0.0
    o = np.argsort(ang)
    c = np.cumsum(np.array(wts)[o])
    med = float(np.array(ang)[o][np.searchsorted(c, c[-1] / 2)])   # trung vị có trọng số
    spread = float(np.std(ang))
    return round(med, 2) if 0.4 <= abs(med) <= 3.0 and spread < 1.8 else 0.0


def learn_style(folder):
    """Học gu màu từ thư mục ảnh mẫu -> style.json."""
    from .filter import analyze
    rows = [analyze(os.path.join(folder, f)) for f in sorted(os.listdir(folder))
            if f.lower().endswith((".jpg", ".jpeg", ".png"))]
    sts = [r["st"] for r in rows if "st" in r]
    style = {k: round(float(np.median([s[k] for s in sts])), 2)
             for k in ("Lmed", "Lp5", "Lp95", "a", "b", "chroma", "clip")}
    fl = [s["Lface"] for s in sts if "Lface" in s]
    style["Lface"] = round(float(np.median(fl)), 2) if fl else 62.0
    style["n_samples"] = len(sts)
    with open(STYLE_FILE, "w", encoding="utf-8") as f:
        json.dump(style, f, indent=2)
    return style


def load_style():
    try:
        with open(STYLE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:   # gu mặc định: sáng, sạch, trung tính hơi ấm
        return {"Lmed": 58, "Lp5": 12, "Lp95": 93, "a": 0.5, "b": 3.0, "chroma": 14, "clip": 0.01, "Lface": 62}


def _c(v, lo, hi):
    return int(round(max(lo, min(hi, v))))


def params(st, style, iso=None, strength=0.85):
    """Thông số Camera Raw cho 1 ảnh, kéo về gu mẫu và ưu tiên khuôn mặt đủ sáng."""
    L = st["Lmed"]
    tgt = style["Lmed"]
    if "Lface" in st:   # ưu tiên mặt: 60% theo mặt, 40% theo tổng thể
        tgt_face = 3 * math.log2((style["Lface"] + 16) / (st["Lface"] + 16))
        ev = 0.6 * tgt_face + 0.4 * 3 * math.log2((tgt + 16) / (L + 16))
    else:
        ev = 3 * math.log2((tgt + 16) / (L + 16))
    ev = ev * K["ev"] * strength
    ev = max(-0.6, ev * 0.6) if ev < 0 else min(1.5, ev)   # làm tối nhẹ tay hơn làm sáng
    after95 = st["Lp95"] + ev * 8
    p = {
        "Ex12": round(ev, 2),
        "Hi12": -_c(15 + 2.5 * max(0, after95 - style["Lp95"]) + 800 * st["clip"], 0, 55),
        "Sh12": _c((10 + 2.0 * (style["Lp5"] - st["Lp5"])) * strength, 0, 55),
        "Cr12": _c((style["Lp95"] - style["Lp5"] - (st["Lp95"] - st["Lp5"])) * 0.6 * strength, -15, 20),
        "Temp": _c(-(st["b"] - style["b"]) * K["temp"] * strength, -25, 25),
        "Tint": _c(-(st["a"] - style["a"]) * K["tint"] * strength, -30, 30),
        "Vibr": _c((style["chroma"] - st["chroma"]) * K["vib"] * strength, -8, 20),
        "Cl12": 5,
        "Shrp": 30,
        "LNR": 25 if (iso or 0) >= 3200 else 15 if (iso or 0) >= 1600 else 5,
    }
    return p


RATIOS = {True: (4 / 3, 16 / 9), False: (3 / 4, 9 / 16)}   # (mặc định, phương án hẹp hơn)


def _window(A, R, c, size):
    """Cửa sổ crop tỉ lệ R trên ảnh tỉ lệ A, căn giữa tại c (chuẩn hóa) theo trục bị cắt."""
    if R < A:   # cắt chiều ngang
        w = R / A
        x0 = min(max(c[0] - w / 2, 0), 1 - w)
        return [x0, 0.0, x0 + w, 1.0]
    h = A / R   # cắt chiều dọc
    y0 = min(max(c[1] - h / 2, 0), 1 - h)
    return [0.0, y0, 1.0, y0 + h]


def crop_box(W, H, faces):
    """Chọn tỉ lệ (16:9, 9:16, 3:4, 4:3) + khung crop giữ trọn mặt người. Trả về (tên tỉ lệ, [x0,y0,x1,y1])."""
    A = W / H
    land = A >= 1
    if faces:
        xs0 = min(x - 0.5 * w for x, y, w, h in faces); xs1 = max(x + 1.5 * w for x, y, w, h in faces)
        ys0 = min(y - 0.7 * h for x, y, w, h in faces); ys1 = max(y + 2.5 * h for x, y, w, h in faces)
        roi = [max(0, xs0), max(0, ys0), min(1, xs1), min(1, ys1)]
        c = ((roi[0] + roi[2]) / 2, (roi[1] + roi[3]) / 2 - 0.03)
    else:
        roi, c = [0.3, 0.3, 0.7, 0.7], (0.5, 0.5)
    names = {4 / 3: "4x3", 16 / 9: "16x9", 3 / 4: "3x4", 9 / 16: "9x16"}
    main, alt = RATIOS[land]
    box = _window(A, alt, c, None)
    fits = box[0] <= roi[0] + 1e-3 and box[2] >= roi[2] - 1e-3 and box[1] <= roi[1] + 1e-3 and box[3] >= roi[3] - 1e-3
    extent = (roi[3] - roi[1]) if land else (roi[2] - roi[0])
    if faces and fits and extent < 0.5:
        return names[alt], [round(v, 4) for v in box]
    return names[main], [round(v, 4) for v in _window(A, main, c, None)]
