"""LỚP MÀU (đổ sau khi đã cân bằng sáng + cân trắng) và CHỈNH MẪU.

1. skin_look(): đưa da về tông của kiểu chỉnh, liều lượng TỰ TĂNG GIẢM theo từng ảnh (không tấm nào cũng một mức):
   da đã hồng/đậm sẵn -> giảm; da đang lệch tím hoặc lệch vàng -> kéo về dải màu da tự nhiên trước; da tối -> không
   ép trắng; ảnh nắng ấm -> nhẹ tay. Nguồn tham khảo: số đo da người châu Á (Xiao 2017: a*≈10–12, b*≈14–17,
   góc màu 51–59°), quy tắc "vàng không được thấp hơn hồng" của dân retouch, nguyên tắc cân trắng trước rồi mới lên màu.
2. adjust(): các thanh kéo kiểu Photoshop (Sáng, Tương phản, Vùng sáng, Vùng tối, Nhiệt độ, Tint, Độ rực, Lớp màu da).
3. pick_hard() + blend(): chủ dự án chỉnh tay 5 ảnh khó nhất; app lưu phần CHÊNH so với bản tự động và áp cho các ảnh
   còn lại theo độ giống nhau về ánh sáng (ảnh càng giống ảnh mẫu nào thì theo mẫu đó nhiều hơn)."""
import math

import cv2
import numpy as np

from .tune import _srgb_to_L, _lin_to_srgb

SLIDERS = [  # (khóa, nhãn, min, max, mặc định)
    ("ev", "Sáng", -100, 100, 0),
    ("contrast", "Tương phản", -100, 100, 0),
    ("hi", "Vùng sáng", -100, 100, 0),
    ("sh", "Vùng tối", -100, 100, 0),
    ("temp", "Nhiệt độ (xanh ↔ vàng)", -100, 100, 0),
    ("tint", "Tint (lục ↔ hồng)", -100, 100, 0),
    ("sat", "Độ rực màu", -100, 100, 0),
    ("look", "Lớp màu da (%)", 0, 200, 100),
]
NEUTRAL = {k: d for k, _, _, _, d in SLIDERS}


# ---------------------------------------------------------------- lớp màu da tự điều tiết
def _face_skin(rgb, faces):
    """Màu da (L*, a*, b*) giữa mặt từng người. faces: [x, y, w, h] pixel."""
    out = []
    H, W = rgb.shape[:2]
    for x, y, fw, fh in faces:
        x0, y0 = int(max(0, x + fw * 0.2)), int(max(0, y + fh * 0.25))
        roi = rgb[y0:int(min(H, y0 + fh * 0.6)), x0:int(min(W, x0 + fw * 0.6))]
        if roi.size < 90:
            continue
        lb = cv2.cvtColor(np.ascontiguousarray(roi), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
        ycc = cv2.cvtColor(np.ascontiguousarray(roi), cv2.COLOR_RGB2YCrCb).reshape(-1, 3)
        sk = (ycc[:, 0] > 50) & (ycc[:, 1] > 133) & (ycc[:, 1] < 175) & (ycc[:, 2] > 77) & (ycc[:, 2] < 130)
        if sk.sum() < 20:
            continue
        out.append(((x, y, fw, fh), (float(np.median(lb[sk, 0])) / 2.55, float(np.median(lb[sk, 1])) - 128,
                                     float(np.median(lb[sk, 2])) - 128)))
    return out


def skin_shift(Lm, am, bm, P, warm=False):
    """Lượng chỉnh (dL, da, db) cho MỘT người + tỉ lệ áp (0..1) + lý do. Tông đích = P["skin"], nhưng:
    - chỉ đi một phần quãng đường, tối đa ~4 đơn vị màu -> không tấm nào bị nhuộm;
    - việc THÊM hồng bị giảm một nửa khi da đã đậm màu (chroma > 20) hoặc cảnh nắng ấm;
    - sau khi chỉnh, góc màu da phải nằm trong dải tự nhiên của kiểu (hue_min..62°): lệch tím -> thêm vàng,
      lệch vàng -> bớt vàng. Đây là phần giữ cho da HÀI HÒA dù ánh sáng mỗi tấm một khác;
    - da tối (L* < 55): không ép sáng lên, chỉ nâng rất nhẹ."""
    Lt, at, bt = P["skin"]
    k = 0.6 * P["tone"]
    why = []
    da, db = at - am, bt - bm
    if da > 0 and (math.hypot(am, bm) > 20 or warm):
        da *= 0.5
        why.append("da đã đậm màu/cảnh ấm → bớt hồng")
    da, db = k * da, k * db
    n = math.hypot(da, db)
    if n > 4:
        da, db = da * 4 / n, db * 4 / n
    a2, b2 = am + da, bm + db
    lo, hi = math.radians(P.get("hue_min", 42)), math.radians(62)
    if a2 > 3:
        h = math.atan2(b2, a2)
        if h < lo:                                           # lệch hồng tím -> kéo về phía vàng
            fix = min(a2 * math.tan(lo) - b2, 5.0)
            db += fix
            da -= min(0.35 * fix, 2.0)
            why.append("da lệch hồng tím → thêm ấm")
        elif h > hi:                                         # lệch vàng -> bớt vàng
            db -= min(b2 - a2 * math.tan(hi), 5.0)
            why.append("da lệch vàng → bớt vàng")
    n = math.hypot(da, db)
    if n > 6:                                                # tổng lượng dịch màu có trần: phần ám màu còn lại là việc của cân trắng
        da, db = da * 6 / n, db * 6 / n
    dL = float(np.clip(Lt - Lm, 0, P["max_dl"])) * k * (0.4 if Lm < 55 else 1.0)
    if Lm < 55:
        why.append("da tối → không ép trắng")
    move = math.hypot(da, db)
    return (dL, da, db), move, "; ".join(why)


def skin_look(rgb, P, mult=1.0, faces=None, warm=False):
    """Đổ lớp màu da lên ảnh ĐÃ cân bằng. mult: hệ số của thanh "Lớp màu da" (1.0 = mức app tự chọn).
    Trả về (ảnh, thông tin {n, move, why})."""
    from .faces import detect
    from .retouch import _tone
    info = {"n": 0, "move": 0.0, "why": ""}
    if mult <= 0 or P["tone"] <= 0:
        return rgb, info
    H, W = rgb.shape[:2]
    if faces is None:
        faces = [f[:4] for f in detect(rgb, min_rel=0.02)[:12] if f[2] >= max(40, 0.018 * max(H, W))]
    sm = cv2.resize(rgb, (64, 64), interpolation=cv2.INTER_AREA).astype(np.int16)
    if np.abs(sm - sm.mean(axis=2, keepdims=True)).mean() < 2.5:      # ảnh trắng đen
        return rgb, info
    jobs, why, mv = [], set(), []
    for box, (Lm, am, bm) in _face_skin(rgb, faces):
        (dL, da, db), move, w = skin_shift(Lm, am, bm, P, warm)
        jobs.append((box, (Lm, am, bm), (dL * mult, da * mult, db * mult)))
        mv.append(move * mult)
        if w:
            why.update(w.split("; "))
    if not jobs:
        return rgb, info
    info.update(n=len(jobs), move=round(float(np.mean(mv)), 1), why="; ".join(sorted(why)))
    return _tone(rgb, jobs), info


# ---------------------------------------------------------------- thanh kéo
def adjust_lut(adj):
    """Bảng tra 256x1x3 cho Sáng / Tương phản / Vùng sáng / Vùng tối / Nhiệt độ / Tint.
    Mọi đường cong GIỮ điểm đen và điểm trắng (không cháy, không bệt) và luôn đơn điệu."""
    g = lambda k: float(adj.get(k, 0)) / 100
    v = np.arange(256, dtype=np.float64) / 255
    L, _ = _srgb_to_L(v)
    t = L / 100
    bell = 4 * t * (1 - t)
    t2 = t + 0.18 * g("ev") * bell
    t2 = t2 + 0.55 * g("contrast") * (t - 0.5) * bell
    t2 = t2 + 0.16 * g("hi") * np.clip((t - 0.5) / 0.5, 0, 1) * bell
    t2 = t2 + 0.16 * g("sh") * np.clip((0.5 - t) / 0.5, 0, 1) * bell
    L2 = np.maximum.accumulate(np.clip(t2, 0, 1)) * 100
    lin = np.where(L2 > 8, ((L2 + 16) / 116) ** 3, L2 / 903.3)
    gain = np.ones(3)
    da, db = 8.0 * g("tint"), 10.0 * g("temp")
    if da or db:
        px = np.array([[[65, 0, 0], [65, da, db]]], np.float32)
        c = np.clip(cv2.cvtColor(px, cv2.COLOR_LAB2RGB)[0].astype(np.float64), 0, 1)
        gain = _srgb_to_L(c[1])[1] / np.maximum(_srgb_to_L(c[0])[1], 1e-4)
        gain = gain / (0.2126 * gain[0] + 0.7152 * gain[1] + 0.0722 * gain[2])
    lut = np.stack([_lin_to_srgb(lin * k) for k in gain], axis=1)
    return np.clip(np.round(lut * 255), 0, 255).astype(np.uint8).reshape(256, 1, 3)


def is_neutral(adj):
    return not adj or all(abs(float(adj.get(k, d)) - d) < 0.5 for k, d in NEUTRAL.items() if k != "look")


def adjust(rgb, adj):
    """Áp các thanh kéo (trừ "look" — lớp màu da do skin_look lo) lên ảnh. Xử lý theo dải, nhẹ bộ nhớ."""
    if is_neutral(adj):
        return rgb
    out = cv2.LUT(rgb, adjust_lut(adj))
    s = 1 + 0.6 * float(adj.get("sat", 0)) / 100
    if abs(s - 1) > 0.004:
        for y0 in range(0, out.shape[0], 1024):
            blk = out[y0:y0 + 1024].astype(np.float32)
            gray = blk @ np.array([0.299, 0.587, 0.114], np.float32)
            # độ rực (vibrance): màu đang nhạt thì tăng nhiều, màu đã đậm (và da) tăng ít -> không lòe loẹt
            ch = (blk.max(axis=2) - blk.min(axis=2)) / 255
            k = 1 + (s - 1) * (1 - 0.6 * ch) if s > 1 else np.full(ch.shape, s, np.float32)
            out[y0:y0 + 1024] = np.clip(gray[..., None] + (blk - gray[..., None]) * k[..., None] + 0.5, 0, 255).astype(np.uint8)
    return out


# ---------------------------------------------------------------- chỉnh mẫu
def features(r):
    """Đặc trưng ánh sáng của một ảnh (từ số đo trên ảnh GỐC) để so độ giống nhau."""
    st = r["st"]
    Lf = st.get("Lface", st["Lmed"])
    return np.array([Lf / 8, st["Lmed"] / 10, (Lf - st["Lmed"]) / 12, st.get("a", 0) / 4, st.get("b", 0) / 4,
                     st.get("skin_a", 13) / 5, st.get("skin_b", 12) / 5, st.get("clip", 0) * 8,
                     min(r.get("iso") or 0, 6400) / 3200], np.float32)


def hardness(r, P):
    """Ảnh càng khó cân bằng điểm càng cao: mặt quá tối/sáng, ngược sáng, ám màu nặng, cháy sáng, ISO cao, da lệch màu."""
    st = r["st"]
    Lf = st.get("Lface", st["Lmed"])
    goal = P["Lface"] if "Lface" in st else P["Lmed"]
    hue = math.degrees(math.atan2(st.get("skin_b", 12), max(st.get("skin_a", 13), 1e-3)))
    return (abs(goal - Lf) / 8 + abs(Lf - st["Lmed"]) / 15 + math.hypot(st.get("a", 0), st.get("b", 0)) / 4
            + st.get("clip", 0) * 10 + (1.0 if (r.get("iso") or 0) >= 3200 else 0.0)
            + max(0, 42 - hue) / 15 + max(0, hue - 62) / 15)


def pick_hard(rows, P, n=5):
    """Chọn n ảnh khó nhất NHƯNG khác nhau về ánh sáng (không chọn 5 tấm cùng một cảnh): tấm khó nhất trước,
    các tấm sau là tấm vừa khó vừa xa các tấm đã chọn nhất."""
    if len(rows) <= n:
        return list(range(len(rows)))
    F = np.stack([features(r) for r in rows])
    hd = np.array([hardness(r, P) for r in rows], np.float32)
    pick = [int(hd.argmax())]
    dmin = np.linalg.norm(F - F[pick[0]], axis=1)
    hn = hd / max(float(hd.max()), 1e-6)
    while len(pick) < n:
        sc = dmin * (0.5 + hn)
        sc[pick] = -1
        j = int(sc.argmax())
        pick.append(j)
        dmin = np.minimum(dmin, np.linalg.norm(F - F[j], axis=1))
    return pick


def blend(samples, r, sigma=1.6):
    """Thông số thanh kéo cho ảnh r, suy từ các ảnh mẫu [(đặc trưng, adj)]: trung bình có trọng số theo độ giống nhau,
    kéo về trung vị của cả bộ mẫu khi ảnh không giống mẫu nào (không ngoại suy liều)."""
    if not samples:
        return dict(NEUTRAL)
    f = features(r)
    d = np.array([np.linalg.norm(f - sf) for sf, _ in samples])
    w = np.exp(-(d / sigma) ** 2)
    out = {}
    for k, dflt in NEUTRAL.items():
        vals = np.array([float(a.get(k, dflt)) for _, a in samples])
        out[k] = round(float((np.dot(w, vals) + 0.35 * np.median(vals)) / (w.sum() + 0.35)), 1)
    return out
