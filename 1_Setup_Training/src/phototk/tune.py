"""Đo histogram/màu, tính thông số Camera Raw (nhẹ tay, đồng đều theo cảnh), góc nghiêng và khung crop."""
import os, json, math
import numpy as np, cv2

from . import ROOT

STYLE_FILE = os.path.join(ROOT, "style.json")
# Độ nhạy thanh trượt Camera Raw đo trên Photoshop 23.5 (đơn vị L*/a*/b* trên mỗi nấc)
SENS = {"ev": 17.0, "temp": 0.25, "tint": 0.2, "bk": 0.14, "hi": 0.086, "cr_lo": 0.12}
# Đích ở bước Photoshop: mặt chủ thể sáng vừa, vùng trắng trung tính. Tông "trắng hồng" của da
# (theo ảnh mẫu chủ dự án duyệt: da L*≈80, a*≈14, b*≈2–5) làm ở bước retouch, chỉ trên vùng da.
TARGET = {"Lface": 63.0, "Lmed": 50.0, "Lp5": 5.0, "skin_a": 13.0, "skin_b": 13.0}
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
    s["bright_bg"] = float(((ch < 10) & (L > 80)).mean())     # nền trắng/sáng trung tính (studio high-key)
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
    v, wv, xs = [], [], []
    for x1, y1, x2, y2 in lines[:, 0]:
        ln = math.hypot(x2 - x1, y2 - y1)
        if ln < H / 10 or not (0.15 * W < (x1 + x2) / 2 < 0.85 * W):
            continue
        d = (math.degrees(math.atan2(y2 - y1, x2 - x1)) % 180) - 90
        if abs(d) < 5:
            v.append(d)
            wv.append(ln)
            xs.append((x1 + x2) / 2)
    if len(v) < 4 or sum(wv) < 1.2 * H:
        return 0.0
    v, wv, xs = np.array(v), np.array(wv), np.array(xs)
    # Méo phối cảnh (chụp ngước/chúi): cột bên trái và bên phải nghiêng NGƯỢC nhau -> đó không phải ảnh nghiêng.
    # Chỉ coi là nghiêng khi hai nửa ảnh cùng lệch về một phía và gần bằng nhau.
    lf, rt = xs < W / 2, xs >= W / 2
    if wv[lf].sum() < 0.3 * H or wv[rt].sum() < 0.3 * H:
        return 0.0
    if abs(float(np.average(v[lf], weights=wv[lf])) - float(np.average(v[rt], weights=wv[rt]))) > 0.8:
        return 0.0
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
    hk = st.get("bright_bg", 0) > 0.3           # nền trắng studio: nền sáng là CHỦ Ý, không phải cháy
    if hk and "Lface" in st:
        ev = (P["Lface"] + 4 - st["Lface"]) / SENS["ev"]       # chỉ theo mặt; nền trắng không kéo tối cả ảnh
    ev = _soft(ev, 0.12) * strength
    if st["clip"] > 0.05 and ev > 0 and not hk:   # đã có vùng cháy (màn LED, cửa sổ): không đẩy sáng nhiều
        ev = min(ev, 0.3)
    ev = max(P["ev_dn"], min(P["ev_up"], ev))
    if hk:
        ev = max(ev, -0.25)
    p = {"Ex12": round(ev, 2), "Cr12": P["Cr12"]}
    p95 = st["Lp95"] + SENS["ev"] * ev * 0.5
    p["Hi12"] = _c(-max(0, p95 - 92) / SENS["hi"] - 150 * st["clip"] + P["hi_extra"], -45, 0)
    p["Wh12"] = -10 if st["clip"] > 0.02 or p95 > 96 else 0
    if hk:   # ghìm highlight mạnh làm nền trắng thành xám, ảnh bệt -> chỉ ghìm nhẹ
        p["Hi12"], p["Wh12"] = max(p["Hi12"], -20), 0
    lo = st["Lp5"] + SENS["ev"] * ev * 0.4 - p["Cr12"] * SENS["cr_lo"]
    p["Bk12"] = _c(-(lo - TARGET["Lp5"]) / SENS["bk"] * 0.6, -25, 10)
    p["Sh12"] = P["sh_base"]
    if "Lface" in st:   # mặt còn tối (ngược sáng) -> mở vùng tối vừa phải
        p["Sh12"] = _c(P["sh_base"] + (P["Lface"] - (st["Lface"] + SENS["ev"] * ev)) * 2.0, 0, 35)
    da, db = cast(st, P["wb_dead"], (13.0, 13.0))        # cân trắng về TRUNG TÍNH; tông da của kiểu là việc của lớp màu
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


# ---------- Cân bằng khép kín: đo lại ảnh SAU khi chỉnh, bù phần còn lệch -> các ảnh sáng/màu ĐỀU nhau ----------
def _srgb_to_L(v):
    lin = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return np.where(lin > 0.008856, 116 * np.cbrt(lin) - 16, 903.3 * lin), lin


def _lin_to_srgb(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)


def balance_lut(dL, Lref, da=0.0, db=0.0):
    """Bảng tra 256x1x3 (uint8): đường cong vùng trung (nâng/hạ dL L* tại mức sáng Lref, GIỮ điểm đen và điểm trắng
    -> không cháy, không bệt) + dịch cân trắng (da, db) bằng hệ số kênh màu trong ánh sáng tuyến tính."""
    v = np.arange(256, dtype=np.float64) / 255
    L, _ = _srgb_to_L(v)
    t, tf = L / 100, min(max(Lref / 100, 0.25), 0.75)
    L2 = np.clip(L + dL * (t * (1 - t)) / (tf * (1 - tf)), 0, 100)
    lin = np.where(L2 > 8, ((L2 + 16) / 116) ** 3, L2 / 903.3)
    g = np.ones(3)
    if da or db:
        px = np.array([[[65, 0, 0], [65, da, db]]], np.float32)             # Lab dạng số thực: L 0..100
        rgb = np.clip(cv2.cvtColor(px, cv2.COLOR_LAB2RGB)[0].astype(np.float64), 0, 1)
        g = _srgb_to_L(rgb[1])[1] / np.maximum(_srgb_to_L(rgb[0])[1], 1e-4)
        g = g / (0.2126 * g[0] + 0.7152 * g[1] + 0.0722 * g[2])          # không đổi độ sáng
    lut = np.stack([_lin_to_srgb(lin * k) for k in g], axis=1)
    return np.clip(np.round(lut * 255), 0, 255).astype(np.uint8).reshape(256, 1, 3)


def finish(rgb, P, cap=8.0, wb_cap=3.0, size=1200):
    """Bước cân bằng cuối (sau Photoshop, trước retouch): đo lại sáng MẶT CHỦ THỂ + điểm trắng trên chính ảnh
    đã chỉnh; còn lệch đích của kiểu chỉnh thì bù bằng đường cong vùng trung + cân trắng (có giới hạn `cap`),
    đo lại để chắc chắn. Mọi ảnh trong lô vì thế về CÙNG một mức sáng mặt -> hết cảnh "tấm sáng tấm tối".
    Trả về (ảnh, thông tin: L mặt trước/sau, lượng bù)."""
    from .faces import detect
    H, W = rgb.shape[:2]
    k = min(1.0, size / max(H, W))
    small = cv2.resize(rgb, (max(8, round(W * k)), max(8, round(H * k))), interpolation=cv2.INTER_AREA) if k < 1 else rgb
    h, w = small.shape[:2]
    faces = [[x / w, y / h, fw / w, fh / h] for x, y, fw, fh, _ in detect(small)]
    st0 = stats(small, faces)
    hk = st0.get("bright_bg", 0) > 0.3
    key = "Lface" if "Lface" in st0 else "Lmed"
    if key == "Lface":
        goal, tol = P["Lface"], 1.0
        if hk:   # nền trắng studio: mặt sáng là chủ ý -> giữ trong khoảng sáng đẹp, không kéo tối làm nền xám
            goal = float(min(max(st0["Lface"], P["Lface"] + 6), P["Lface"] + 14))
    else:   # không có mặt: chỉ kéo một nửa về đích, ảnh vốn tối/sáng có chủ ý thì giữ
        goal, tol = st0["Lmed"] + 0.5 * _soft(P["Lmed"] - st0["Lmed"], 8), 1.5
    dead = max(1.2, 0.6 * P["wb_dead"])
    dL, sa, sb, lut, st = 0.0, 0.0, 0.0, None, st0
    for _ in range(3):
        eL = goal - st[key]
        da, db = cast(st, dead, (13.0, 13.0)) if (st.get("white_frac", 0) >= 0.02 or "skin_b" in st) else (0.0, 0.0)
        if abs(eL) < tol and abs(da) < 0.5 and abs(db) < 0.5:
            break
        n_dL = float(np.clip(dL + (eL if abs(eL) >= tol else 0), -cap, cap))
        n_sa = float(np.clip(sa - 0.8 * da * P["wb"], -wb_cap, wb_cap))
        n_sb = float(np.clip(sb - 0.8 * db * P["wb"], -wb_cap, wb_cap))
        if (n_dL, n_sa, n_sb) == (dL, sa, sb):
            break                                                   # đã chạm giới hạn
        dL, sa, sb = n_dL, n_sa, n_sb
        lut = balance_lut(dL, st0[key], sa, sb)
        st = stats(cv2.LUT(small, lut), faces)
    info = {"key": key, "before": round(st0[key], 1), "after": round(st[key], 1), "goal": round(goal, 1),
            "dL": round(dL, 1), "wb": (round(sa, 1), round(sb, 1)), "faces": len(faces)}
    if lut is None:
        return rgb, info
    return cv2.LUT(rgb, lut), info
