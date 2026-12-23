"""Retouch da tự nhiên: chỉ tác động vùng DA THẬT trên mặt (theo 478 điểm mốc MediaPipe),
tránh mắt, lông mày, môi, tóc mái, viền mặt -> không biến dạng, không mất chi tiết.
1) xóa mụn/đốm (tối hoặc đỏ hơn da quanh)  2) tách 3 dải tần: giữ vân da, chỉ làm đều dải trung
   + dịu đỏ, bớt bóng dầu -> sạch mà vẫn thật, không bệt
3) tông da theo KIỂU CHỈNH đã chọn (styles.py; beauty = trắng hồng theo ảnh mẫu): áp cho mọi vùng da của người đó
   (mặt + cổ + tay) bằng mặt nạ mềm, không mép cứng; nâng sáng theo tỉ lệ (giữ khối), có giới hạn."""
import numpy as np, cv2

from .faces import detect, mesh, sets

# Đích tông da (thang Lab của OpenCV: L 0..255, a/b lệch 128)


def _region(shape, pts, fw):
    """Mặt nạ da: hình bầu dục mặt trừ mắt/lông mày/môi (nới rộng), co vào khỏi viền."""
    S = sets()
    m = np.zeros(shape, np.uint8)
    cv2.fillConvexPoly(m, cv2.convexHull(pts[S["oval"]].astype(np.int32)), 255)
    grow = max(3, int(fw / 14))
    for k in ("leye", "reye", "lbrow", "rbrow", "lips"):
        hull = cv2.convexHull(pts[S[k]].astype(np.int32))
        cv2.fillConvexPoly(m, hull, 0)
        cv2.polylines(m, [hull], True, 0, grow)
    return cv2.erode(m, np.ones((3, 3), np.uint8), iterations=max(1, int(fw / 40)))


def _skin_color(crop):
    ycc = cv2.cvtColor(crop, cv2.COLOR_RGB2YCrCb)
    return cv2.inRange(ycc, (50, 133, 77), (255, 175, 130))


def _mblur(x, w, s):
    """Gaussian chỉ lấy trung bình trong vùng trọng số w (tóc, mắt, nền không lem vào da)."""
    if x.ndim == 3:
        num = cv2.GaussianBlur(x * w[..., None], (0, 0), s)
        return num / (cv2.GaussianBlur(w, (0, 0), s)[..., None] + 1e-4)
    return cv2.GaussianBlur(x * w, (0, 0), s) / (cv2.GaussianBlur(w, (0, 0), s) + 1e-4)


def _odd(v):
    return max(3, int(v) | 1)


def _clean_skin(f, core, m, fw, smooth, mreg=None):
    """Da sạch mà thật (kiểu retouch tay):
    1) xóa mụn/đốm: điểm nhỏ TỐI hơn hoặc ĐỎ hơn da xung quanh -> thay bằng màu da quanh nó + giữ lại vân da;
    2) tách 3 dải tần: vân da/lỗ chân lông (nhỏ) giữ 100%, dải trung (loang, sần, thâm) giảm theo `smooth`,
       dải thấp (khối sáng tối, hình dáng mặt) giữ nguyên -> không bệt, không nhựa;
    3) dịu vùng đỏ quanh mụn + giảm bóng dầu (chỉ một phần, vẫn còn độ bóng tự nhiên)."""
    w = core.astype(np.float32) / 255
    inner = cv2.erode(core, np.ones((3, 3), np.uint8), iterations=max(1, int(fw / 30))) > 0
    lab = cv2.cvtColor(f / 255, cv2.COLOR_RGB2LAB)
    L, A = lab[..., 0], lab[..., 1]

    # 1) mụn / đốm
    kb = _odd(fw / 9)
    Lbg = cv2.medianBlur(np.clip(L * 2.55, 0, 255).astype(np.uint8), kb).astype(np.float32) / 2.55
    Abg = cv2.medianBlur(np.clip(A + 128, 0, 255).astype(np.uint8), kb).astype(np.float32) - 128
    score = (Lbg - L) + 0.9 * np.maximum(A - Abg, 0)
    sp = ((score > 4.5) & inner).astype(np.uint8)
    n, lbl, st, _ = cv2.connectedComponentsWithStats(sp)
    amin, amax = max(4, (fw / 130) ** 2), (fw / 14) ** 2
    keep = [i for i in range(1, n)
            if amin <= st[i, cv2.CC_STAT_AREA] <= amax
            and max(st[i, 2], st[i, 3]) <= 3 * max(1, min(st[i, 2], st[i, 3]))]   # bỏ nếp nhăn/viền dài
    if keep:
        spot = np.isin(lbl, keep).astype(np.uint8)
        spot = cv2.dilate(spot, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (_odd(fw / 70),) * 2))
        ms = cv2.GaussianBlur(spot.astype(np.float32), (0, 0), max(0.8, fw / 200))
        sf = max(0.8, fw / 300)
        fine = f - cv2.GaussianBlur(f, (0, 0), sf)
        around = _mblur(f, w * (1 - spot), max(2.0, fw / 30))
        rep = around + 0.7 * fine
        f = f + ms[..., None] * (rep - f)

    # 2) ba dải tần
    sf, smid = max(1.2, fw / 130), max(4.0, fw / 25)
    g1 = cv2.GaussianBlur(f, (0, 0), sf)
    g2 = cv2.GaussianBlur(g1, (0, 0), smid)
    res = g2 + (1 - 0.6 * smooth) * (g1 - g2) + (f - g1)
    f = f + m[..., None] * (res - f)

    # 3) dịu đỏ + bớt bóng dầu
    lab = cv2.cvtColor(np.clip(f, 0, 255) / 255, cv2.COLOR_RGB2LAB)
    L, A = lab[..., 0], lab[..., 1]
    wm = np.maximum(w, 0.02)
    red = np.maximum(A - _mblur(A, wm, fw / 10) - 2, 0)
    lab[..., 1] = A - 0.6 * smooth * m * red
    shine = np.maximum(L - _mblur(L, wm, fw / 5) - 3, 0)          # bóng dầu = vùng sáng hơn da quanh
    ms = m if mreg is None else np.maximum(m, mreg)               # gồm cả đốm bóng cháy trắng (không mang màu da)
    lab[..., 0] = L - min(0.5, 0.6 * smooth) * ms * shine
    return cv2.cvtColor(lab, cv2.COLOR_LAB2RGB) * 255


INNER_LIPS = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308, 324, 318, 402, 317, 14, 87, 178, 88, 95]


def _even_color(f, reg, core, fw, k=0.85):
    """Cân màu đều trên mặt: vùng bị ánh đèn lệch SẮC (mảng vàng/xanh một bên má, trán) được xoay sắc độ về
    màu da chung của chính mặt đó. Chỉ xoay hue ở tần số thấp; giữ độ đậm (chroma), độ sáng, khối, vân da."""
    lab = cv2.cvtColor(np.clip(f, 0, 255) / 255, cv2.COLOR_RGB2LAB)
    sk = core > 0
    if sk.sum() < 50:
        return f
    A, B = lab[..., 1], lab[..., 2]
    at, bt = float(np.median(A[sk])), float(np.median(B[sk]))
    w = np.maximum(reg.astype(np.float32) / 255, 1e-3)
    mreg = cv2.GaussianBlur(reg.astype(np.float32) / 255, (0, 0), max(2.0, fw / 20))
    al, bl = _mblur(A, w, max(3.0, fw / 7)), _mblur(B, w, max(3.0, fw / 7))
    dh = np.arctan2(bl, al) - np.arctan2(bt, at)
    dh = (dh + np.pi) % (2 * np.pi) - np.pi
    dh = np.sign(dh) * np.maximum(np.abs(dh) - 0.06, 0)          # lệch nhỏ (~3°) là tự nhiên: giữ
    dh *= np.clip(np.hypot(al, bl) / 6, 0, 1)                     # vùng gần trung tính: không xoay
    r = -k * mreg * np.clip(dh, -0.8, 0.8)
    c, s_ = np.cos(r), np.sin(r)
    lab[..., 1], lab[..., 2] = A * c - B * s_, A * s_ + B * c
    return cv2.cvtColor(lab, cv2.COLOR_LAB2RGB) * 255


def _teeth(f, pts, fw, gray):
    """Trắng răng VỪA PHẢI: chỉ trong lòng miệng (điểm mốc môi trong), chỉ điểm sáng không đỏ
    (bỏ lợi, lưỡi, kẽ tối); giảm ngả vàng còn ~45%, sáng thêm tối đa +6 L* -> sạch mà không giả."""
    poly = pts[INNER_LIPS].astype(np.int32)
    mouth = np.zeros(f.shape[:2], np.uint8)
    cv2.fillPoly(mouth, [poly], 255)
    if mouth.sum() / 255 < (fw / 25) ** 2:          # miệng khép: không có răng
        return f
    lab = cv2.cvtColor(np.clip(f, 0, 255) / 255, cv2.COLOR_RGB2LAB)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    inside = mouth > 0
    Lm = float(np.percentile(L[inside], 70))
    t = inside & (L > max(45, Lm - 22)) & (A < 14)
    if t.sum() < 0.12 * inside.sum():
        return f
    m = cv2.GaussianBlur(t.astype(np.float32), (0, 0), max(0.8, fw / 250)) * (mouth / 255.0)
    lab[..., 0] = L + m * np.clip((90 - L) * 0.35, 0, 6)
    if not gray:
        lab[..., 2] = B - m * 0.55 * np.maximum(B - 2, 0)
        lab[..., 1] = A - m * 0.3 * np.maximum(A - 1, 0)
    return cv2.cvtColor(lab, cv2.COLOR_LAB2RGB) * 255


def retouch(rgb, smooth=0.5):
    """Làm sạch da (mụn, mịn 3 dải tần, đều màu mặt, răng) — KHÔNG đổi tông da (tông da là việc của look.skin_look).
    Trả về (ảnh đã retouch, số mặt đã làm). Mặt quá nhỏ (< 60px) không đụng tới."""
    out = rgb.copy()
    H, W = rgb.shape[:2]
    faces_done = []
    sm = cv2.resize(rgb, (64, 64), interpolation=cv2.INTER_AREA).astype(np.int16)
    gray = np.abs(sm - sm.mean(axis=2, keepdims=True)).mean() < 2.5   # ảnh trắng đen: không có màu da
    found = detect(rgb, min_rel=0.02)[:12]
    for face in found:
        fw = face[2]
        if fw < max(60, 0.022 * max(H, W)):   # mặt quá nhỏ so với ảnh: không retouch (không thấy rõ, dễ làm hỏng)
            continue
        pts = mesh(out, face)
        if pts is None:
            continue
        x0, y0 = int(max(0, pts[:, 0].min() - fw * 0.1)), int(max(0, pts[:, 1].min() - fw * 0.1))
        x1, y1 = int(min(W, pts[:, 0].max() + fw * 0.1)), int(min(H, pts[:, 1].max() + fw * 0.1))
        if x1 - x0 < 20 or y1 - y0 < 20:
            continue
        crop = out[y0:y1, x0:x1].copy()
        # Mặt rất to (ảnh 26-60MP chụp cận): tính trên bản thu về ~900px rồi chỉ CỘNG phần thay đổi lên pixel gốc
        # -> nhanh gấp nhiều lần, và vân da mịn nhất của ảnh gốc được giữ 100% (không bệt).
        sc = min(1.0, 900.0 / fw)
        if sc < 1:
            work = cv2.resize(crop, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
            p, fws = (pts - [x0, y0]) * sc, fw * sc
        else:
            work, p, fws = crop, pts - [x0, y0], fw
        reg = _region(work.shape[:2], p, fws)
        if gray:   # không dùng màu được -> bỏ tóc mái/râu theo độ sáng
            Y = cv2.cvtColor(work, cv2.COLOR_RGB2GRAY)
            core = reg & cv2.inRange(Y, int(0.55 * np.median(Y[reg > 0])) if (reg > 0).any() else 60, 255)
        else:
            core = reg & _skin_color(work)   # bỏ tóc mái/nền
        if core.mean() < 8:
            continue
        m = cv2.GaussianBlur(core.astype(np.float32) / 255, (0, 0), max(1.5, fws / 35))
        mreg = cv2.GaussianBlur(reg.astype(np.float32) / 255, (0, 0), max(1.5, fws / 35))
        f = work.astype(np.float32)
        if not gray:
            f = _even_color(f, reg, core, fws)
        f = _clean_skin(f, core, m, fws, smooth, mreg)
        f = _teeth(f, p, fws, gray)
        if sc < 1:
            delta = cv2.resize(np.clip(f, 0, 255) - work.astype(np.float32), (crop.shape[1], crop.shape[0]),
                               interpolation=cv2.INTER_CUBIC)
            f = crop.astype(np.float32) + delta
            core = cv2.resize(core, (crop.shape[1], crop.shape[0]), interpolation=cv2.INTER_NEAREST)
        out[y0:y1, x0:x1] = np.clip(f + 0.5, 0, 255).astype(np.uint8)
        # đo màu da mặt (sau làm mịn) để nhận vùng da cùng người
        labc = cv2.cvtColor(out[y0:y1, x0:x1], cv2.COLOR_RGB2LAB).astype(np.float32)
        sk = core > 0
        faces_done.append((face, [float(np.median(labc[:, :, i][sk])) for i in range(3)]))
    return out, len(faces_done)


def _tone(img, faces):
    """Cộng lượng chỉnh tông da (dL, da, db) của từng người lên vùng da của người đó.
    faces: [(khung mặt pixel, (L*, a*, b*) da hiện tại, (dL, da, db))]. Không có mép cứng ở bất kỳ đâu:
    - vùng ảnh hưởng của mỗi người = hình bầu dục mềm (đầu + thân), tính ở độ phân giải thấp rồi phóng to mượt;
    - mặt nạ màu da = độ gần màu da mặt của chính người đó, làm mờ rộng -> không loang lổ theo râu/bóng tối;
    - nhiều người đứng sát nhau: lượng chỉnh được trộn theo trọng số -> không có vệt/sọc giữa mặt."""
    if not faces:
        return img
    H, W = img.shape[:2]
    # Lượng chỉnh là trường MƯỢT -> tính trên ảnh thu nhỏ (nhanh, ít RAM) rồi áp lên ảnh đủ pixel theo từng dải
    # (ảnh 60MP không cần vài GB bộ nhớ, pixel gốc chỉ bị cộng thêm một lượng mượt: không mất nét).
    q = min(1.0, 1400 / max(H, W))
    sm = cv2.resize(img, (max(8, round(W * q)), max(8, round(H * q))), interpolation=cv2.INTER_AREA) if q < 1 else img
    h, w = sm.shape[:2]
    lab = cv2.cvtColor(sm, cv2.COLOR_RGB2LAB).astype(np.float32)
    L, a, b = lab[..., 0] / 2.55, lab[..., 1] - 128, lab[..., 2] - 128
    k = 8                                                    # lưới thô 1/8 để tính vùng ảnh hưởng
    gy, gx = np.mgrid[0:h:k, 0:w:k].astype(np.float32)
    acc_w = np.zeros(L.shape, np.float32)
    acc = [np.zeros(L.shape, np.float32) for _ in range(3)]
    skin_any = cv2.GaussianBlur(_skin_color(sm).astype(np.float32) / 255, (0, 0), 2) > 0.15
    for (x, y, fw, fh), (Lm, am, bm), (dL, da, db) in faces:
        x, y, fw, fh = x * q, y * q, fw * q, fh * q
        cx, cy = x + fw / 2, y + fh / 2
        # bầu dục: rộng ~1.6 mặt mỗi bên, kéo xuống thân ~5 mặt, lên trên ~0.8 mặt
        dy = np.where(gy < cy, (gy - cy) / (0.8 * fh), (gy - cy) / (5.0 * fh))
        sp = np.exp(-(((gx - cx) / (1.6 * fw)) ** 2 + dy ** 2) * 1.2)
        sp = cv2.resize(sp, (w, h), interpolation=cv2.INTER_LINEAR)
        d = np.hypot(a - am, (b - bm) * 0.8)
        col = np.exp(-(d / 12.0) ** 2) * np.clip((L - (Lm - 40)) / 15, 0, 1) * skin_any
        col = cv2.GaussianBlur(col.astype(np.float32), (0, 0), max(2.5, fw / 6))
        wgt = sp * col
        for c, v in zip(acc, (dL, da, db)):
            c += wgt * v
        acc_w += wgt
    norm = np.maximum(acc_w, 1e-4)
    amt = np.minimum(acc_w, 1.0)                            # trộn mượt giữa nhiều người
    maps = np.dstack([c / norm * amt for c in acc]).astype(np.float32)
    if float(np.abs(maps).max()) < 0.05:
        return img
    # chỉ xử lý vùng chữ nhật có lượng chỉnh (quanh người) thay vì cả tấm ảnh -> nhanh hơn nhiều với ảnh 26-60MP
    nz = np.abs(maps).max(axis=2) > 0.02
    ys, xs = np.where(nz.any(1))[0], np.where(nz.any(0))[0]
    X0, X1 = max(0, int(xs[0] / q) - 4), min(W, int((xs[-1] + 1) / q) + 4)
    Y0, Y1 = max(0, int(ys[0] / q) - 4), min(H, int((ys[-1] + 1) / q) + 4)
    out = img.copy()
    step = 512
    for y0 in range(Y0, Y1, step):
        y1 = min(Y1, y0 + step)
        # vị trí tương ứng trên bản đồ thu nhỏ (nội suy song tuyến, liền mạch giữa các dải)
        M = np.array([[q, 0, (X0 + 0.5) * q - 0.5], [0, q, (y0 + 0.5) * q - 0.5]], np.float32)
        m = cv2.warpAffine(maps, M, (X1 - X0, y1 - y0), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                           borderMode=cv2.BORDER_REPLICATE)
        lb = cv2.cvtColor(np.ascontiguousarray(img[y0:y1, X0:X1]), cv2.COLOR_RGB2LAB).astype(np.float32)
        Ls = lb[..., 0] / 2.55
        gain = np.clip(Ls / 70.0, 0.5, 1.1)                   # vùng tối nâng ít hơn -> giữ khối sáng-tối
        lb[..., 0] = np.minimum(Ls + m[..., 0] * gain, np.maximum(Ls, 93)) * 2.55
        lb[..., 1] += m[..., 1]
        lb[..., 2] += m[..., 2]
        res = cv2.cvtColor(np.clip(lb + 0.5, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
        keep = np.abs(m).max(axis=2) < 0.02                   # ngoài vùng da: giữ nguyên pixel gốc (không làm tròn qua Lab)
        res[keep] = img[y0:y1, X0:X1][keep]
        out[y0:y1, X0:X1] = res
    return out
