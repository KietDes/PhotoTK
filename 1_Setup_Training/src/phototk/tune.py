"""Đo histogram/màu, tính thông số Camera Raw (nhẹ tay, đồng đều theo cảnh), góc nghiêng và khung crop."""
import os, json, math
import numpy as np, cv2

from . import ROOT

STYLE_FILE = os.path.join(ROOT, "style.json")
# Độ nhạy thanh trượt Camera Raw đo trên Photoshop 23.5 (đơn vị L*/a*/b* trên mỗi nấc)
SENS = {"ev": 17.0, "temp": 0.25, "tint": 0.2, "bk": 0.14, "hi": 0.086, "cr_lo": 0.12}
# Đích ở bước Photoshop: mặt chủ thể sáng vừa, vùng trắng trung tính. Tông "trắng hồng" của da
# (theo ảnh mẫu chủ dự án duyệt: da L*≈80, a*≈14, b*≈2–5) làm ở bước retouch, chỉ trên vùng da.
TARGET = {"Lface": 63.0, "Lmed": 50.0, "Lp5": 5.0, "skin_a": 14.0, "skin_b": 10.0}
LIMIT = {"ev_up": 0.7, "ev_dn": -0.6, "temp": 24, "tint": 10}


def _main_faces(faces):
    """Mặt chủ thể: mặt lớn nhất + các mặt cỡ >= 60% mặt lớn nhất (tối đa 3). Khán giả nhỏ phía sau không tính."""
    big = [f for f in faces if f[2] >= 0.02]
    if not big:
        return []
    return [f for f in big if f[2] >= 0.6 * big[0][2]][:3]


def stats(rgb, faces=()):
    """Thống kê Lab: histogram độ sáng (L 0..100), điểm trắng (a,b), độ bão hòa, sáng & màu da MẶT CHỦ THỂ."""
    h, w = rgb.shape[:2]
    small = cv2.resize(rgb, (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(small, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
    L, a, b = lab[:, 0] * 100 / 255, lab[:, 1] - 128, lab[:, 2] - 128
    ch = np.hypot(a, b)
    s = {"Lmed": float(np.median(L)), "Lp5": float(np.percentile(L, 5)), "Lp95": float(np.percentile(L, 95)),
         "chroma": float(ch.mean()), "clip": float((L > 98).mean())}
    # Điểm trắng: các vùng sáng gần trung tính (áo trắng, trần, tường trắng) — bỏ vùng cháy và màn LED
    m = (ch < 12) & (L > 55) & (L < 97)
    s["white_frac"] = float(m.mean())
    if m.sum() > 100:
        wm = m & (L >= np.percentile(L[m], 60))
        s["a"], s["b"] = float(np.median(a[wm])), float(np.median(b[wm]))
    else:
        s["a"] = s["b"] = 0.0
    fl, sa, sb, ws = [], [], [], []
    for x, y, fw, fh in _main_faces(faces):
        x0, y0 = int(x * w + fw * w * 0.2), int(y * h + fh * h * 0.25)
        roi = rgb[y0:int(y0 + fh * h * 0.6), x0:int(x0 + fw * w * 0.6)]   # giữa mặt, tránh tóc/nền
        if roi.size < 30:
            continue
        lb = cv2.cvtColor(roi, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
        ycc = cv2.cvtColor(roi, cv2.COLOR_RGB2YCrCb).reshape(-1, 3)
        sk = (ycc[:, 0] > 50) & (ycc[:, 1] > 133) & (ycc[:, 1] < 175) & (ycc[:, 2] > 77) & (ycc[:, 2] < 130)
        if sk.sum() > 15:
            fl.append(float(np.median(lb[sk, 0])) * 100 / 255)
            sa.append(float(np.median(lb[sk, 1])) - 128)
            sb.append(float(np.median(lb[sk, 2])) - 128)
            ws.append(fw)
    if fl:
        wt = np.array(ws) / sum(ws)
        s.update(Lface=float(np.dot(fl, wt)), skin_a=float(np.dot(sa, wt)), skin_b=float(np.dot(sb, wt)))
    return s


_LSD = None


def tilt(gray):
    """Góc nghiêng (độ, dương = ảnh xoay chiều kim đồng hồ). Dựa trên cạnh ĐỨNG ở vùng giữa ảnh (cột, cửa,
    màn hình, khung tường) — không bị méo phối cảnh như cạnh ngang. Trả 0 nếu không đủ chắc chắn."""
    global _LSD
    H, W = gray.shape
    if _LSD is None:
        _LSD = cv2.createLineSegmentDetector()
    lines = _LSD.detect(cv2.GaussianBlur(gray, (3, 3), 0))[0]
    if lines is None:
        return 0.0
    v, wv = [], []
    for x1, y1, x2, y2 in lines[:, 0]:
        ln = math.hypot(x2 - x1, y2 - y1)
        if ln < H / 10 or not (0.15 * W < (x1 + x2) / 2 < 0.85 * W):
            continue
        d = (math.degrees(math.atan2(y2 - y1, x2 - x1)) % 180) - 90
        if abs(d) < 5:
            v.append(d)
            wv.append(ln)
    if len(v) < 4 or sum(wv) < 1.2 * H:
        return 0.0
    v, wv = np.array(v), np.array(wv)
    bins = np.arange(-5, 5.01, 0.25)
    hist, _ = np.histogram(v, bins, weights=wv)
    k = int(hist.argmax())
    sel = (v >= bins[k] - 0.25) & (v < bins[k + 1] + 0.25)
    ang = float(np.average(v[sel], weights=wv[sel]))
    share = float(wv[sel].sum() / wv.sum())
    return round(ang, 2) if 0.4 <= abs(ang) <= 3.5 and share >= 0.6 else 0.0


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


def _soft(x, dead):
    """Bỏ phần lệch nhỏ (vùng chết) — ảnh đã ổn thì không đụng."""
    return math.copysign(max(0.0, abs(x) - dead), x)


def cast(st, dead=2.0, skin_ab=None):
    """Ước lượng ám màu (da, db) theo điểm trắng (60%) + da mặt (40%). Dương = ám vàng (b) / ám hồng (a)."""
    T = dict(TARGET)
    if skin_ab:
        T["skin_a"], T["skin_b"] = skin_ab
    has_w = st.get("white_frac", 0) >= 0.02
    has_s = "skin_b" in st
    if has_w and has_s:
        db = 0.6 * st["b"] + 0.4 * (st["skin_b"] - T["skin_b"])
        da = 0.6 * st["a"] + 0.4 * (st["skin_a"] - T["skin_a"])
    elif has_w:
        db, da = st["b"], st["a"]
    elif has_s:
        db, da = st["skin_b"] - T["skin_b"], st["skin_a"] - T["skin_a"]
    else:
        return 0.0, 0.0
    return _soft(da, dead), _soft(db, dead)


def params(st, style=None, iso=None, strength=1.0, P=None):
    """Thông số Camera Raw NHẸ TAY theo kiểu chỉnh P (styles.py): phơi sáng theo mặt chủ thể, giữ vùng sáng
    (không cháy), cân trắng theo điểm trắng + da (có vùng chết, giới hạn). Ảnh đã đẹp thì gần như giữ nguyên."""
    from .styles import get
    P = P or get(None)
    Lm = LIMIT
    if "Lface" in st:
        ev = 0.75 * (P["Lface"] - st["Lface"]) / SENS["ev"] + 0.25 * (P["Lmed"] - st["Lmed"]) / SENS["ev"]
    else:
        ev = (P["Lmed"] - st["Lmed"]) / SENS["ev"]
    ev = _soft(ev, 0.12) * strength
    if st["clip"] > 0.05 and ev > 0:        # đã có vùng cháy (màn LED, cửa sổ): không đẩy sáng nhiều
        ev = min(ev, 0.3)
    ev = max(P["ev_dn"], min(P["ev_up"], ev))
    p = {"Ex12": round(ev, 2), "Cr12": P["Cr12"]}
    p95 = st["Lp95"] + SENS["ev"] * ev * 0.5
    p["Hi12"] = _c(-max(0, p95 - 92) / SENS["hi"] - 150 * st["clip"] + P["hi_extra"], -60, 0)
    p["Wh12"] = -10 if st["clip"] > 0.02 or p95 > 96 else 0
    lo = st["Lp5"] + SENS["ev"] * ev * 0.4 - p["Cr12"] * SENS["cr_lo"]
    p["Bk12"] = _c(-(lo - TARGET["Lp5"]) / SENS["bk"] * 0.6, -25, 10)
    p["Sh12"] = P["sh_base"]
    if "Lface" in st:   # mặt còn tối (ngược sáng) -> mở vùng tối vừa phải
        p["Sh12"] = _c(P["sh_base"] + (P["Lface"] - (st["Lface"] + SENS["ev"] * ev)) * 2.0, 0, 35)
    da, db = cast(st, P["wb_dead"], (P["skin"][1], P["skin"][2] + 1))
    p["Temp"] = _c(-0.8 * db / SENS["temp"] * strength * P["wb"] + P["temp_bias"], -Lm["temp"], Lm["temp"])
    p["Tint"] = _c(-0.6 * da / SENS["tint"] * strength * P["wb"] + P["tint_bias"], -Lm["tint"], Lm["tint"])
    p["Vibr"] = _c(((style or {}).get("chroma", 15) - st["chroma"]) * 2, 0, P["vibr_max"])
    p["Cl12"] = P["Cl12"]
    p["Shrp"] = P["Shrp"]
    base = 25 if (iso or 0) >= 3200 else 15 if (iso or 0) >= 1600 else 5
    p["LNR"] = int(min(60, base * P["nr"]))
    p["CNR"] = int(min(60, 25 * max(1.0, P["nr"] * 0.8)))
    return p


def harmonize(rows, gap=180, color=18.0):
    """Đồng đều theo cảnh: các ảnh chụp liền nhau, cùng không gian/ánh sáng -> cân trắng gần như giống nhau,
    phơi sáng kéo về trung vị nhóm. Tránh tấm xanh tấm vàng trong cùng một cảnh."""
    rows = sorted(rows, key=lambda r: (r.get("time") or 0, r["file"]))
    groups = []
    for r in rows:
        if groups:
            p = groups[-1][-1]
            dt = abs((r.get("time") or 0) - (p.get("time") or 0))
            diff = float(np.abs(np.array(r["thumb"]) - np.array(p["thumb"])).mean())
            if dt <= gap and diff <= color:
                groups[-1].append(r)
                continue
        groups.append([r])
    for g in groups:
        if len(g) < 2:
            continue
        mt = float(np.median([r["acr"]["Temp"] for r in g]))
        mi = float(np.median([r["acr"]["Tint"] for r in g]))
        me = float(np.median([r["acr"]["Ex12"] for r in g]))
        for r in g:
            a = r["acr"]
            a["Temp"] = int(round(0.3 * a["Temp"] + 0.7 * mt))
            a["Tint"] = int(round(0.3 * a["Tint"] + 0.7 * mi))
            a["Ex12"] = round(0.7 * a["Ex12"] + 0.3 * me, 2)
    return len(groups)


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


def _cut(box, b):
    """Khung cắt ngang một phần đáng kể (10–90%) của vùng b."""
    iw = max(0, min(box[2], b[2]) - max(box[0], b[0]))
    ih = max(0, min(box[3], b[3]) - max(box[1], b[1]))
    area = max(1e-9, (b[2] - b[0]) * (b[3] - b[1]))
    f = iw * ih / area
    return 0.1 < f < 0.9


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
    # đầu của MỌI người thấy được (kể cả mặt nhỏ): khung không được cắt ngang -> hoặc giữ trọn, hoặc bỏ hẳn
    others = [[x - 0.35 * w, y - 0.6 * h, x + 1.35 * w, y + 1.2 * h] for x, y, w, h in faces[:30] if w >= 0.008]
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
                if any(_cut(box, o) for o in others):
                    continue                                               # không cắt ngang người khác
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
                score = -6.0 * leg - 4.0 * lack - 2.0 * third - 2.5 * (1 - s) - orient - (0.3 if R in (16 / 9, 9 / 16) else 0)
                if best is None or score > best[0]:
                    best = (score, R, box)
    if best is None:   # đông người/sát mép: khung lớn nhất căn theo đầu
        box = _window(A, main, gx, (hy0 + by1) / 2)
        return NAMES[main], [round(v, 4) for v in box]
    return NAMES[best[1]], [round(v, 4) for v in best[2]]
