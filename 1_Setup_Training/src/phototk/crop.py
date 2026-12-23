"""Bố cục: dáng người, vùng tay, khung crop đúng tỉ lệ (không bao giờ kéo dãn ảnh)."""
import numpy as np, cv2

NAMES = {4 / 3: "4x3", 16 / 9: "16x9", 3 / 4: "3x4", 9 / 16: "9x16"}
# Tỉ lệ chuẩn (ngang:dọc). 3:2 / 2:3 là khung gốc của máy ảnh: chỉ dùng khi GIỮ NGUYÊN khung gốc.
RATIOS = {"4x3": (4, 3), "16x9": (16, 9), "3x4": (3, 4), "9x16": (9, 16), "3x2": (3, 2), "2x3": (2, 3)}
FULL = [0.0, 0.0, 1.0, 1.0]


def frame_name(A):
    """Tên tỉ lệ chuẩn của khung có tỉ lệ A (sai số < 1.2%), không khớp thì "gốc"."""
    for n, (a, b) in RATIOS.items():
        if abs(A - a / b) < 0.012 * a / b:
            return n
    return "gốc"


def pixel_rect(W, H, box, ratio):
    """Khung chuẩn hóa -> khung pixel nguyên (x, y, w, h) nằm trọn trong ảnh W x H.
    Với tỉ lệ chuẩn a:b thì w = a*k, h = b*k (k nguyên) -> ĐÚNG tỉ lệ tuyệt đối, không cần kéo dãn."""
    x0, y0, x1, y1 = box
    cw, ch = (x1 - x0) * W, (y1 - y0) * H
    if ratio in RATIOS:
        a, b = RATIOS[ratio]
        k = max(1, int(min(cw / a, ch / b, W / a, H / b) + 1e-6))
        w, h = a * k, b * k
    else:
        w, h = min(W, max(1, int(round(cw)))), min(H, max(1, int(round(ch))))
    px = int(round(min(max((x0 + x1) / 2 * W - w / 2, 0), W - w)))
    py = int(round(min(max((y0 + y1) / 2 * H - h / 2, 0), H - h)))
    return px, py, w, h


def out_size(w, h, long_edge):
    """Kích thước xuất: giữ nguyên pixel khi long_edge = 0 hoặc ảnh nhỏ hơn; thu nhỏ thì MỘT hệ số cho cả 2 chiều."""
    if not long_edge or max(w, h) <= long_edge:
        return w, h
    s = long_edge / max(w, h)
    return max(1, round(w * s)), max(1, round(h * s))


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


def limbs(rgb, faces):
    """Vùng da KHÔNG phải mặt/cổ (tay, cánh tay) dạng hộp chuẩn hóa [x0,y0,x1,y1] -> crop không cắt ngang tay.
    faces: [x,y,w,h] chuẩn hóa."""
    H, W = rgb.shape[:2]
    s = 400 / max(W, H)
    sm = cv2.resize(rgb, (max(1, round(W * s)), max(1, round(H * s))), interpolation=cv2.INTER_AREA)
    h, w = sm.shape[:2]
    m = cv2.inRange(cv2.cvtColor(sm, cv2.COLOR_RGB2YCrCb), (60, 136, 80), (255, 172, 125))
    for x, y, fw, fh in faces[:30]:          # bỏ mặt + cổ
        cv2.rectangle(m, (int((x - 0.25 * fw) * w), int((y - 0.6 * fh) * h)),
                      (int((x + 1.25 * fw) * w), int((y + 1.9 * fh) * h)), 0, -1)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(m)
    fa = max([fw * w * fh * h for x, y, fw, fh in faces[:8]] or [w * h * 0.004])
    out = []
    for i in range(1, n):
        if st[i, 4] >= max(12, 0.12 * fa):
            x0, y0, bw, bh = st[i, :4]
            out.append([round(x0 / w, 4), round(y0 / h, 4), round((x0 + bw) / w, 4), round((y0 + bh) / h, 4)])
    return out[:20]


def person_mask(rgb, faces, size=320, out=128):
    """Dáng người THẬT (cả tay áo rộng, mũ, hoa, bằng cầm tay) bằng GrabCut của OpenCV, lấy mặt làm mốc.
    Offline, không cần model. Trả về mặt nạ uint8 (0/1) cạnh dài `out` px, hoặc None nếu không có người."""
    big = [f for f in faces if f[2] >= 0.015][:8]
    if not big:
        return None
    H, W = rgb.shape[:2]
    k = size / max(H, W)
    sm = cv2.resize(rgb, (max(8, round(W * k)), max(8, round(H * k))), interpolation=cv2.INTER_AREA)
    h, w = sm.shape[:2]
    m = np.full((h, w), cv2.GC_PR_BGD, np.uint8)
    top = h
    lo, hi = w, 0
    for x, y, fw, fh in big:
        x, y, fw, fh = x * w, y * h, fw * w, fh * h
        top = min(top, y - 1.6 * fh)
        lo, hi = min(lo, x - 3.2 * fw), max(hi, x + 4.2 * fw)
        m[max(0, int(y - 1.1 * fh)):, max(0, int(x - 2.2 * fw)):int(x + 3.2 * fw)] = cv2.GC_PR_FGD
    for x, y, fw, fh in big:
        x, y, fw, fh = x * w, y * h, fw * w, fh * h
        m[max(0, int(y + 0.2 * fh)):int(y + 0.9 * fh), max(0, int(x + 0.2 * fw)):int(x + 0.8 * fw)] = cv2.GC_FGD
        m[max(0, int(y + 1.3 * fh)):int(min(h, y + 2.6 * fh)), max(0, int(x + 0.3 * fw)):int(x + 0.7 * fw)] = cv2.GC_FGD
    if top > 2:
        m[:int(top)] = cv2.GC_BGD
    if lo > 2:
        m[:, :int(lo)] = cv2.GC_BGD
    if hi < w - 2:
        m[:, int(hi):] = cv2.GC_BGD
    ring = np.zeros_like(m, bool)
    ring[:2], ring[:, :2], ring[:, -2:] = True, True, True          # viền trên/trái/phải: nhiều khả năng là nền
    m[ring & (m == cv2.GC_PR_FGD)] = cv2.GC_PR_BGD
    try:
        bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        cv2.grabCut(cv2.cvtColor(sm, cv2.COLOR_RGB2BGR), m, None, bg, fg, 4, cv2.GC_INIT_WITH_MASK)
    except cv2.error:
        return None
    mk = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.uint8)
    mk = cv2.morphologyEx(mk, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lbl, st, _ = cv2.connectedComponentsWithStats(mk)
    keep = {lbl[int(min(h - 1, (y + 0.5 * fh) * h)), int(min(w - 1, (x + 0.5 * fw) * w))] for x, y, fw, fh in big}
    mk = np.isin(lbl, [i for i in keep if i]).astype(np.uint8)
    q = out / max(h, w)
    return cv2.resize(mk, (max(4, round(w * q)), max(4, round(h * q))), interpolation=cv2.INTER_NEAREST)


_LSD = None


def scene(gray):
    """Đặc điểm bố cục của CẢNH (không tính người), đo trên ảnh xám:
    sym  : độ đối xứng trái-phải (0..1) quanh trục `axis` (vị trí x chuẩn hóa) — sân khấu, cổng, kiến trúc chụp chính diện;
    vp   : điểm tụ [x, y] của các đường dẫn (lối đi, hàng ghế, mép tường hội tụ) hoặc None;
    Dùng để chọn kiểu bố cục: đối xứng / trung tâm / đường dẫn / 1-3."""
    global _LSD
    g = cv2.resize(gray, (192, max(8, round(192 * gray.shape[0] / gray.shape[1]))), interpolation=cv2.INTER_AREA)
    e = cv2.GaussianBlur(np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1)), (0, 0), 1.5)
    W = e.shape[1]
    best, axis = 0.0, 0.5
    for cx in np.arange(0.38, 0.621, 0.02):
        c0 = int(round(cx * W))
        hw = min(c0, W - c0)
        L, R = e[:, c0 - hw:c0], e[:, c0:c0 + hw][:, ::-1]
        a, b = L - L.mean(), R - R.mean()
        v = float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-6))
        if v > best:
            best, axis = v, float(cx)
    out = {"sym": round(best, 2), "axis": round(axis, 3), "vp": None}
    # điểm tụ: giao điểm của các đoạn thẳng XIÊN dài (bỏ đường đứng/ngang), tìm cụm giao điểm dày nhất
    if _LSD is None:
        _LSD = cv2.createLineSegmentDetector()
    k = 640 / max(gray.shape)
    sm = cv2.resize(gray, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else gray
    h, w = sm.shape
    lines = _LSD.detect(cv2.GaussianBlur(sm, (3, 3), 0))[0]
    if lines is None:
        return out
    segs = []
    for x1, y1, x2, y2 in lines[:, 0]:
        ln = float(np.hypot(x2 - x1, y2 - y1))
        ang = abs(np.degrees(np.arctan2(y2 - y1, x2 - x1))) % 180
        ang = min(ang, 180 - ang)
        if ln >= 0.12 * max(h, w) and 12 <= ang <= 78:
            segs.append((ln, x1, y1, x2, y2))
    segs = sorted(segs, reverse=True)[:36]
    if len(segs) < 5:
        return out
    pts, wts = [], []
    for i in range(len(segs)):
        l1, x1, y1, x2, y2 = segs[i]
        for j in range(i + 1, len(segs)):
            l2, x3, y3, x4, y4 = segs[j]
            d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
            if abs(d) < 1e-3 * l1 * l2:                          # gần song song
                continue
            px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / d
            py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / d
            if -0.3 * w < px < 1.3 * w and -0.3 * h < py < 1.3 * h:
                pts.append((px / w, py / h))
                wts.append(l1 * l2)
    if len(pts) < 8:
        return out
    pts, wts = np.array(pts), np.array(wts)
    H2, xe, ye = np.histogram2d(pts[:, 0], pts[:, 1], bins=[16, 16], range=[[-0.3, 1.3], [-0.3, 1.3]], weights=wts)
    H2 = cv2.GaussianBlur(H2.astype(np.float32), (3, 3), 0.8)
    ix, iy = np.unravel_index(int(H2.argmax()), H2.shape)
    near = (np.abs(pts[:, 0] - (xe[ix] + xe[ix + 1]) / 2) < 0.1) & (np.abs(pts[:, 1] - (ye[iy] + ye[iy + 1]) / 2) < 0.1)
    share = float(wts[near].sum() / wts.sum())
    if share >= 0.3 and near.sum() >= 6:
        vx, vy = np.average(pts[near], axis=0, weights=wts[near])
        if 0.05 < vx < 0.95 and 0.05 < vy < 0.95:
            out["vp"] = [round(float(vx), 3), round(float(vy), 3)]
            out["vp_share"] = round(share, 2)
    return out


def _hcut(edge, b, lo=0.12, hi=0.88):
    """Cạnh ngang `edge` (tọa độ y) đi xuyên qua vùng b (không phải sát mép trên/dưới)."""
    return b[1] + lo * (b[3] - b[1]) < edge < b[1] + hi * (b[3] - b[1])


def _vcut(edge, b, lo=0.12, hi=0.88):
    return b[0] + lo * (b[2] - b[0]) < edge < b[0] + hi * (b[2] - b[0])


def crop_box(W, H, faces, min_frac=0.78, hands=(), pmask=None, yaw=(), scene=None):
    """Crop NHẸ TAY theo DÁNG NGƯỜI THẬT (pmask từ person_mask), ưu tiên KHÔNG LÀM HỎNG ảnh:
    - người chụp đã chọn khung: chỉ gọt về tỉ lệ chuẩn và chỉnh bố cục trong phạm vi nhỏ (khung >= 80% ảnh gốc),
      không tự ý cắt sâu làm mất người/bối cảnh;
    - giữ trọn đầu (kể cả mũ) mọi người; KHÔNG mép trái/phải nào cắt vào người (tay áo, vai, hoa...),
      trừ chỗ ảnh gốc vốn đã cắt sẵn;
    - người ở giữa khung, khoảng trống hai bên cân; khoảng trên đầu 3–12%;
    - mép dưới: đủ chân, hoặc ngực / giữa đùi; không cắt ngang tay (hands), eo, gối, cổ chân;
    - không tỉ lệ nào crop được mà không cắt người (ảnh thẻ, ảnh chật khung) -> giữ khung gốc ("goc").
    BỐ CỤC được chọn theo từng ảnh (không phải lúc nào cũng nhét người vào giữa):
    - "đối xứng": cảnh đối xứng trái-phải (sân khấu, cổng) + người nhìn thẳng đứng trên trục -> trục nằm giữa khung;
    - "nhóm": từ 2 người -> cả nhóm cân giữa;
    - "1/3": một người quay mặt sang bên -> đặt ở đường 1/3, chừa KHOẢNG NHÌN phía trước mặt; hoặc người chụp
      đã chủ ý đặt lệch -> đưa về đường 1/3 gần nhất (không kéo ngược vào giữa);
    - "trung tâm": một người nhìn thẳng, chụp cận -> giữa khung;
    - "đường dẫn": có điểm tụ (lối đi, hàng ghế, mép tường hội tụ) -> không bao giờ cắt mất điểm tụ.
    Đường mắt đặt gần 1/3 trên với ảnh chân dung/bán thân.
    faces: [x,y,w,h] chuẩn hóa (lớn -> nhỏ). yaw: hướng mặt tương ứng (faces.detect full). scene: crop.scene().
    Trả về (tên tỉ lệ, khung [x0,y0,x1,y1], tên bố cục)."""
    scene = scene or {}
    vp = scene.get("vp")
    A = W / H
    land = A >= 1
    big = [f for f in faces if f[2] >= 0.015]
    main = (4 / 3) if land else (3 / 4)
    if not big:   # không có người rõ: khung gốc đã là tỉ lệ chuẩn thì giữ nguyên toàn cảnh, không thì cắt giữa
        if frame_name(A) != "gốc":
            return frame_name(A), list(FULL), "toàn cảnh"
        ax = scene.get("axis", 0.5) if scene.get("sym", 0) >= 0.6 else (vp[0] if vp else 0.5)
        return NAMES[main], [round(v, 4) for v in _window(A, main, ax, 0.5)], "toàn cảnh"
    big = [f for f in big if f[2] >= 0.45 * big[0][2]] or big[:1]      # chủ thể (bỏ người nhỏ phía xa)
    heads = [[x - 0.4 * w, y - 1.0 * h, x + 1.4 * w, y + 1.25 * h] for x, y, w, h in big]
    # mặt phụ (người phía sau) chỉ chặn crop khi đủ lớn: mặt nhỏ / dò nhầm (hình in trên khăn, bằng) không được làm hỏng khung
    others = [[x - 0.35 * w, y - 0.6 * h, x + 1.35 * w, y + 1.2 * h] for x, y, w, h in faces[:30] if w >= max(0.008, 0.35 * big[0][2])]
    hy0 = max(0, min(b[1] for b in heads))
    fy = float(np.median([y for x, y, w, h in big]))
    fh = float(np.median([h for x, y, w, h in big]))
    by1 = min(1, max(y + 6.6 * h for x, y, w, h in big))
    group = len(big) >= 3
    hands = [b for b in hands if b[1] > fy]
    if pmask is not None and pmask.sum() > 20:
        P = pmask.astype(np.float32)
        mh, mw = P.shape
        rows = np.where(P.any(1))[0]
        py0 = min(hy0, rows[0] / mh)                                   # đỉnh đầu/mũ
        by1 = min(1.0, (rows[-1] + 1) / mh)                            # chân/mép dưới người THẬT (không đoán theo mặt)
        tot_rows = P.sum(1)
    else:
        P = None
        py0 = hy0
    xs = [x + w / 2 for x, y, w, h in big]
    cx_face = (min(xs) + max(xs)) / 2
    # ---- chọn kiểu bố cục ----
    y0 = 0.0
    if len(big) == 1 and len(yaw) and big[0][2] >= 0.05:
        y0 = float(np.clip(yaw[0], -1.5, 1.5))
    axis = float(scene.get("axis", 0.5))
    lead = 0                                                             # +1: chừa khoảng bên phải, -1: bên trái
    if len(big) >= 2:
        comp, tx = "nhóm cân giữa", 0.5
    elif scene.get("sym", 0) >= 0.6 and abs(y0) < 0.25 and abs(cx_face - axis) < 0.08:
        comp, tx = "đối xứng", 0.5
    elif abs(y0) >= 0.25:
        lead = 1 if y0 > 0 else -1
        comp, tx = ("1/3, khoảng nhìn bên " + ("phải" if lead > 0 else "trái")), (0.38 if lead > 0 else 0.62)
    elif abs(cx_face - 0.5) >= 0.10 and fh < 0.30:
        comp, tx = "1/3", (0.36 if cx_face < 0.5 else 0.64)
    else:
        comp, tx = "trung tâm", 0.5
    if vp:
        comp += " + đường dẫn"
    eye = fy + 0.42 * fh                                                 # đường mắt (YuNet: khung mặt từ trán tới cằm)

    def judge(box, R, s):
        if not all(_inside(box, [max(0, b[0]), max(0, b[1]), min(1, b[2]), min(1, b[3])]) for b in heads):
            return None                                                 # không bao giờ cắt đầu
        if any(_cut(box, o) for o in others):
            return None
        cw, ch = box[2] - box[0], box[3] - box[1]
        side = 0.0
        if P is not None:
            r0, r1 = int(box[1] * mh), max(int(box[1] * mh) + 1, int(round(box[3] * mh)))
            c0, c1 = int(round(box[0] * mw)), int(round(box[2] * mw))
            sub = P[r0:r1]
            inside = sub[:, c0:c1].sum() + 1e-6
            out_l = sub[:, :c0].sum() if box[0] > 0.004 else 0.0
            out_r = sub[:, c1:].sum() if box[2] < 0.996 else 0.0
            side = (out_l + out_r) / inside                             # phần người bị mép trái/phải cắt mất
            cols = np.where(sub[:, c0:c1].any(0))[0]
            if len(cols):
                px0, px1 = (c0 + cols[0]) / mw, (c0 + cols[-1] + 1) / mw
            else:
                px0, px1 = box[0], box[2]
        else:
            px0 = max(box[0], min(x - 1.6 * w for x, y, w, h in big))
            px1 = min(box[2], max(x + 2.6 * w for x, y, w, h in big))
        lg, rg = (px0 - box[0]) / cw, (box[2] - px1) / cw              # khoảng trống trái/phải
        # vị trí chủ thể theo kiểu bố cục đã chọn (mặt luôn chắc hơn mặt nạ dáng người)
        fx = (cx_face - box[0]) / cw
        bal = abs(fx - tx)
        if tx == 0.5:
            bal += 0.4 * abs(lg - rg)                                    # trung tâm/nhóm: hai bên cân
            if comp.startswith("đối xứng"):
                bal += abs(axis - (box[0] + box[2]) / 2) / cw            # trục đối xứng nằm giữa khung
        elif lead:
            front, back = (rg, lg) if lead > 0 else (lg, rg)
            bal += 0.6 * max(0.0, back - front)                          # phía trước mặt phải thoáng hơn phía sau gáy
        line = 0.0
        if vp and not (box[0] + 0.05 * cw < vp[0] < box[2] - 0.05 * cw and box[1] + 0.05 * ch < vp[1] < box[3] - 0.05 * ch):
            line = 1.0                                                   # cắt mất điểm tụ của đường dẫn
        empty = max(0, lg + rg - 0.45)                                   # người quá nhỏ theo bề ngang
        hand = sum(1 for b in hands if box[3] < 1 - 1e-3 and b[1] - 0.3 * fh <= box[3] <= b[3] + 0.8 * fh
                   and b[2] > box[0] and b[0] < box[2])                 # mép dưới phải cách xa tay (tay áo rủ thấp hơn bàn tay)
        k = (box[3] - fy) / fh
        leg = 0.0 if box[3] >= min(by1, 0.997) - 1e-3 or 1.6 <= k <= 2.4 or 3.6 <= k <= 4.4 else 1.0
        room = (py0 - box[1]) / ch
        # khoảng trống trên đầu chỉ là lỗi với ảnh chân dung (mặt to); người nhỏ giữa bối cảnh (cổng, băng rôn) thì GIỮ bối cảnh
        port = float(np.clip((fh / ch - 0.05) / 0.07, 0, 1))
        rp = max(0, room - 0.12) * 6 * port + (max(0, 0.03 - room) * 10 if box[1] > 1e-3 else 0)
        rf = fh / ch                                                    # cỡ cảnh: cận mặt / bán thân / toàn thân
        te = 0.40 if rf >= 0.30 else (0.33 if rf >= 0.12 else None)
        eyep = abs((eye - box[1]) / ch - te) * port if te else 0.0     # đường mắt gần 1/3 trên
        orient = 0.0 if (R >= 1) == land else 3.0                     # không xoay khung dọc thành ngang (và ngược lại)
        far = 0.0 if R == near else 1.0                              # ưu tiên tỉ lệ chuẩn GẦN khung gốc nhất (cắt ít nhất)
        return (-60.0 * side - 4.0 * hand - 2.5 * leg - 3.0 * rp - 8.0 * bal * port - 1.5 * empty * port
                - 3.0 * eyep - 3.0 * line - 12.0 * (1 - s) - 9.0 * max(0.0, keep_near - cw * ch) - orient - far)

    near = min((4 / 3, 16 / 9, 3 / 4, 9 / 16), key=lambda R: abs(np.log(R / A)))
    # phần ảnh còn lại nếu chỉ gọt về tỉ lệ chuẩn gần nhất; cắt nhiều hơn mức này (đổi sang tỉ lệ hẹp hơn) bị trừ điểm nặng:
    # bố cục đẹp hơn một chút KHÔNG đáng để mất một phần tư tấm ảnh
    keep_near = min(near / A, A / near)
    best = None
    for R in (4 / 3, 16 / 9, 3 / 4, 9 / 16):
        w0, h0 = ((R / A, 1.0) if R < A else (1.0, A / R))
        for s in (1.0, 0.96, 0.92, 0.88, 0.84, 0.8):
            if max(w0 * s * A, h0 * s) / max(A, 1) < min_frac:
                continue
            cw, ch = w0 * s, h0 * s
            cys = ([py0 - hr * ch + ch / 2 for hr in (0.03, 0.06, 0.09, 0.12)] + [0.5, 1 - ch / 2]
                   + [eye - (t - 0.5) * ch for t in (0.33, 0.40)])
            cxt = cx_face - (tx - 0.5) * cw                             # vị trí khung để mặt nằm đúng đường bố cục
            for cx in {cxt, cxt - 0.03, cxt + 0.03, cx_face, 0.5, axis}:
                for cy in cys:
                    box = _window(A, R, cx, cy, s)
                    sc = judge(box, R, s)
                    if sc is not None and (best is None or sc > best[0]):
                        best = (sc, NAMES[R], box, comp)
    # khung gốc: dùng khi mọi tỉ lệ chuẩn đều phải cắt vào người
    sc0 = judge([0.0, 0.0, 1.0, 1.0], A, 1.0)
    if sc0 is not None and (best is None or sc0 - 1.5 > best[0]):
        best = (sc0 - 1.5, frame_name(A), list(FULL), "giữ khung gốc (crop sẽ cắt vào người)")
    if best is None:
        return frame_name(A), list(FULL), "giữ khung gốc (crop sẽ cắt vào người)"
    return best[1], [round(v, 4) for v in best[2]], best[3]


def safe_angle(angle, box, W, H, faces):
    """Chỉ xoay thẳng khi việc xoay KHÔNG làm khung phải co vào cắt đầu/mặt ai (xoay buộc khung co lại một ít
    để không lộ góc trống). Không an toàn -> trả 0 (giữ nguyên, không xoay)."""
    if not angle:
        return 0.0
    t = abs(angle) * np.pi / 180
    k = 1 / (np.cos(t) + max(W / H, H / W) * np.sin(t))
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    bw, bh = (box[2] - box[0]) * k / 2, (box[3] - box[1]) * k / 2
    m = 0.5 * np.sin(t)                                                 # điểm ở mép dịch tối đa chừng này khi xoay
    nb = [cx - bw + m, cy - bh + m, cx + bw - m, cy + bh - m]
    for x, y, w, h in [f[:4] for f in faces if f[2] >= 0.015]:
        hb = [max(box[0], x - 0.3 * w), max(box[1], y - 0.8 * h), min(box[2], x + 1.3 * w), min(box[3], y + 1.15 * h)]
        if not _inside(nb, hb):
            return 0.0
    return float(angle)
