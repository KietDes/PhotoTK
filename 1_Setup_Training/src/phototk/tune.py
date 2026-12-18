"""Đo histogram/màu, tính thông số Camera Raw và khung crop cho từng ảnh."""
import os, json, math
import numpy as np, cv2

from . import ROOT

STYLE_FILE = os.path.join(ROOT, "style.json")
# Độ nhạy thanh trượt Camera Raw đo trên Photoshop 23.5 (đơn vị L*/a*/b* trên mỗi nấc)
SENS = {"ev": 17.0, "temp": 0.25, "tint": 0.2, "bk": 0.14, "hi": 0.086, "cr_lo": 0.12}
# Đích cân bằng: histogram trải đủ đen-trắng, mặt sáng, màu trung tính, da trắng hồng
TARGET = {"Lmed": 54.0, "Lface": 66.0, "Lp5": 6.0, "Lp95": 90.0, "a": 0.0, "b": -1.0,
          "skin_a": 16.0, "skin_b": 10.0}


def stats(rgb, faces=()):
    """Thống kê Lab: histogram độ sáng (L 0..100), màu trung tính (a,b), độ bão hòa, sáng & màu da mặt."""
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
    fl, sa, sb = [], [], []
    for x, y, fw, fh in faces[:6]:   # mặt (tọa độ chuẩn hóa 0..1)
        x0, y0 = int(x * w + fw * w * 0.2), int(y * h + fh * h * 0.25)
        roi = rgb[y0:int(y0 + fh * h * 0.6), x0:int(x0 + fw * w * 0.6)]   # giữa mặt, tránh tóc/nền
        if roi.size < 30:
            continue
        lb = cv2.cvtColor(roi, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
        ycc = cv2.cvtColor(roi, cv2.COLOR_RGB2YCrCb).reshape(-1, 3)
        sk = (ycc[:, 1] > 133) & (ycc[:, 1] < 175) & (ycc[:, 2] > 77) & (ycc[:, 2] < 130)
        if sk.sum() > 15:
            fl.append(float(np.median(lb[sk, 0])) * 100 / 255)
            sa.append(float(np.median(lb[sk, 1])) - 128)
            sb.append(float(np.median(lb[sk, 2])) - 128)
    if fl:
        s.update(Lface=float(np.median(fl)), skin_a=float(np.median(sa)), skin_b=float(np.median(sb)))
    return s


def tilt(gray):
    """Góc nghiêng (độ) chỉ từ các đường gần NGANG dài (sân khấu, backdrop, mái); 0 nếu không chắc chắn."""
    H, W = gray.shape
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 60, 160)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 720, 100, minLineLength=W // 5, maxLineGap=6)
    if lines is None:
        return 0.0
    ang, wts = [], []
    for x1, y1, x2, y2 in lines[:, 0]:
        a = math.degrees(math.atan2(y2 - y1, x2 - x1))
        a = (a + 90) % 180 - 90
        if abs(a) < 4:
            ang.append(a)
            wts.append(math.hypot(x2 - x1, y2 - y1))
    if len(ang) < 10:
        return 0.0
    ang = np.array(ang)
    med = float(np.average(ang, weights=wts))
    agree = float(np.mean(np.abs(ang - med) < 0.6))     # đa số đường phải đồng ý
    return round(med, 2) if 0.7 <= abs(med) <= 2.5 and agree >= 0.6 else 0.0


def learn_style(folder):
    """Đo thống kê ảnh mẫu -> style.json (dùng cho độ bão hòa tham chiếu)."""
    from .filter import analyze
    rows = [analyze(os.path.join(folder, f)) for f in sorted(os.listdir(folder))
            if f.lower().endswith((".jpg", ".jpeg", ".png"))]
    sts = [r["st"] for r in rows if "st" in r]
    style = {k: round(float(np.median([s[k] for s in sts])), 2) for k in ("Lmed", "Lp5", "Lp95", "chroma")}
    style["n_samples"] = len(sts)
    with open(STYLE_FILE, "w", encoding="utf-8") as f:
        json.dump(style, f, indent=2)
    return style


def load_style():
    try:
        with open(STYLE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"chroma": 15.0}


def _c(v, lo, hi):
    return int(round(max(lo, min(hi, v))))


def params(st, style=None, iso=None, strength=1.0):
    """Thông số Camera Raw: cân histogram (đen-trung-sáng), ưu tiên mặt, cân nhiệt độ màu về trung tính/da hồng."""
    T = TARGET
    ev_mid = (T["Lmed"] - st["Lmed"]) / SENS["ev"]
    ev = ev_mid
    if "Lface" in st:   # mặt quyết định 65%
        ev = 0.65 * (T["Lface"] - st["Lface"]) / SENS["ev"] + 0.35 * ev_mid
    ev = max(-1.2, min(1.2, ev * strength))
    shift = SENS["ev"] * ev * 0.55          # vùng tối/sáng dịch ít hơn vùng giữa
    cr = 10
    lo = st["Lp5"] + shift - cr * SENS["cr_lo"]
    hi = st["Lp95"] + shift
    p = {"Ex12": round(ev, 2), "Cr12": cr,
         "Bk12": _c(-(lo - T["Lp5"]) / SENS["bk"], -60, 15),
         "Hi12": _c(-(hi - T["Lp95"]) / SENS["hi"] - 600 * st["clip"], -80, 0),
         "Wh12": -15 if st["clip"] > 0.02 else 0,
         "Sh12": 0}
    if "Lface" in st:   # mặt còn tối sau khi chỉnh phơi sáng -> mở vùng tối
        face_after = st["Lface"] + SENS["ev"] * ev
        p["Sh12"] = _c((T["Lface"] - face_after) * 2.5, 0, 40)
    # Cân bằng trắng: 50% theo vùng trung tính, 50% theo màu da (nếu có)
    t_n = -(st["b"] - T["b"]) / SENS["temp"]
    i_n = -(st["a"] - T["a"]) / SENS["tint"]
    if "skin_b" in st:
        t = 0.7 * t_n - 0.3 * (st["skin_b"] - T["skin_b"]) / SENS["temp"]
        i = 0.6 * i_n - 0.4 * (st["skin_a"] - T["skin_a"]) / SENS["tint"]
    else:
        t, i = t_n, i_n
    p["Temp"] = _c(0.7 * t * strength, -20, 6)   # không làm ấm/vàng thêm nhiều
    p["Tint"] = _c(0.5 * i * strength, -12, 8)
    p["Vibr"] = _c(((style or {}).get("chroma", 15) - st["chroma"]) * 4, 0, 12)
    p["Cl12"] = 8
    p["Shrp"] = 35
    p["LNR"] = 25 if (iso or 0) >= 3200 else 15 if (iso or 0) >= 1600 else 5
    return p


NAMES = {4 / 3: "4x3", 16 / 9: "16x9", 3 / 4: "3x4", 9 / 16: "9x16"}


def _window(A, R, cx, cy, s=1.0):
    """Khung tỉ lệ R (cỡ s * lớn nhất) trên ảnh tỉ lệ A, căn tâm (cx, cy) chuẩn hóa, kẹp trong ảnh."""
    w, h = (R / A, 1.0) if R < A else (1.0, A / R)
    w, h = w * s, h * s
    x0 = min(max(cx - w / 2, 0), 1 - w)
    y0 = min(max(cy - h / 2, 0), 1 - h)
    return [x0, y0, x0 + w, y0 + h]


def _inside(box, b):
    return box[0] <= b[0] + 1e-4 and box[1] <= b[1] + 1e-4 and b[2] <= box[2] + 1e-4 and b[3] <= box[3] + 1e-4


def crop_box(W, H, faces, min_frac=0.45):
    """Crop theo bố cục: giữ trọn đầu mọi người, mắt chủ thể gần đường 1/3, chủ thể chiếm vừa khung
    (không dư/thiếu), không cắt ngang chân/khớp gối; tự chọn toàn/trung/cận và 1 trong 4 tỉ lệ.
    faces: [x,y,w,h] chuẩn hóa (lớn -> nhỏ). min_frac: cạnh dài khung >= tỉ lệ này của ảnh gốc."""
    A = W / H
    land = A >= 1
    big = [f for f in faces if f[2] >= 0.015]
    main = (4 / 3) if land else (3 / 4)
    if not big:   # không có người rõ: giữ toàn cảnh, chỉ đổi tỉ lệ
        return NAMES[main], [round(v, 4) for v in _window(A, main, 0.5, 0.5)]
    heads = [[x - 0.35 * w, y - 0.9 * h, x + 1.35 * w, y + 1.25 * h] for x, y, w, h in big]
    hx0, hy0 = max(0, min(b[0] for b in heads)), max(0, min(b[1] for b in heads))
    hx1 = min(1, max(b[2] for b in heads))
    bx0, bx1 = max(0, min(x - 0.9 * w for x, y, w, h in big)), min(1, max(x + 1.9 * w for x, y, w, h in big))
    by1 = min(1, max(y + 7.2 * h for x, y, w, h in big))          # chân (người đứng)
    mx, my, mw, mh = big[0]
    ex, ey = mx + mw / 2, my + 0.4 * mh                              # tâm mặt, đường mắt
    gx = (hx0 + hx1) / 2
    group = len(big) >= 3
    best = None
    for R in (4 / 3, 16 / 9, 3 / 4, 9 / 16):
        for s in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5):
            w0, h0 = ((R / A, 1.0) if R < A else (1.0, A / R))
            if max(w0 * s * A, h0 * s) / max(A, 1) < min_frac:      # giữ đủ độ phân giải
                continue
            for ax in ((0.5,) if group else (1 / 3, 0.5, 2 / 3)):
                cw, ch = w0 * s, h0 * s
                cx = (gx if group else ex) - ax * cw + cw / 2
                cy = ey - ch / 3 + ch / 2                                  # mắt ở 1/3 trên
                box = _window(A, R, cx, cy, s)
                if not all(_inside(box, [max(0, b[0]), max(0, b[1]), min(1, b[2]), min(1, b[3])]) for b in heads):
                    continue                                               # không bao giờ cắt đầu
                # chân: hoặc thấy đủ (toàn thân) hoặc cắt từ hông trở lên (trung/cận), tránh gối/cổ chân
                k = (box[3] - my) / mh
                leg = 0.0 if box[3] >= by1 - 1e-3 or k <= 4.3 else (1.0 if 4.8 <= k <= 7.0 else 0.4)
                # độ lấp đầy: người chiếm ~35–70% khung (không dư/thiếu)
                px0, px1 = max(bx0, box[0]), min(bx1, box[2])
                py0, py1 = max(hy0, box[1]), min(by1, box[3])
                fill = max(0, px1 - px0) * max(0, py1 - py0) / ((box[2] - box[0]) * (box[3] - box[1]))
                lack = max(0, 0.35 - fill) + max(0, fill - 0.75)
                # vị trí chủ thể theo 1/3 (đơn) hoặc cân giữa (nhóm)
                rx = ((gx if group else ex) - box[0]) / (box[2] - box[0])
                third = min(abs(rx - t) for t in ((0.5,) if group else (1 / 3, 0.5, 2 / 3)))
                orient = 0.0 if (R >= 1) == land else 0.6
                score = -3.0 * leg - 4.0 * lack - 2.0 * third - 0.8 * (1 - s) - orient - (0.3 if R in (16 / 9, 9 / 16) else 0)
                if best is None or score > best[0]:
                    best = (score, R, box)
    if best is None:   # đông người/sát mép: khung lớn nhất căn theo đầu
        box = _window(A, main, gx, (hy0 + by1) / 2)
        return NAMES[main], [round(v, 4) for v in box]
    return NAMES[best[1]], [round(v, 4) for v in best[2]]
