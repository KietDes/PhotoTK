"""Retouch da tự nhiên: chỉ tác động vùng DA THẬT trên mặt (theo 478 điểm mốc MediaPipe),
tránh mắt, lông mày, môi, tóc mái, viền mặt -> không biến dạng, không mất chi tiết.
1) xóa mụn nhỏ  2) làm mịn Gaussian tách tần số (giữ kết cấu)  3) tông da trắng hồng theo đích, có giới hạn."""
import numpy as np, cv2

from .faces import detect, mesh, sets

# Đích tông da (thang Lab của OpenCV: L 0..255, a/b lệch 128)
SKIN_L, SKIN_A, SKIN_B = 72 * 2.55, 14.0, 11.0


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


def retouch(rgb, smooth=0.5, tone=1.0):
    out = rgb.copy()
    H, W = rgb.shape[:2]
    for face in detect(rgb, min_rel=0.02)[:12]:
        fw = face[2]
        if fw < 60:          # mặt quá nhỏ: không retouch (không thấy rõ, dễ làm hỏng)
            continue
        pts = mesh(out, face)
        if pts is None:
            continue
        x0, y0 = int(max(0, pts[:, 0].min() - fw * 0.1)), int(max(0, pts[:, 1].min() - fw * 0.1))
        x1, y1 = int(min(W, pts[:, 0].max() + fw * 0.1)), int(min(H, pts[:, 1].max() + fw * 0.1))
        if x1 - x0 < 20 or y1 - y0 < 20:
            continue
        crop = out[y0:y1, x0:x1].copy()
        core = _region(crop.shape[:2], pts - [x0, y0], fw) & _skin_color(crop)   # bỏ tóc mái/nền
        if core.mean() < 8:
            continue
        m = cv2.GaussianBlur(core.astype(np.float32) / 255, (0, 0), max(1.5, fw / 35))

        # 1) Mụn/đốm nhỏ: điểm tối nhỏ nằm sâu trong vùng da
        L = cv2.cvtColor(crop, cv2.COLOR_RGB2LAB)[:, :, 0]
        k = max(5, int(fw / 18) | 1)
        bh = cv2.morphologyEx(L, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        inner = cv2.erode(core, np.ones((3, 3), np.uint8), iterations=max(1, int(fw / 30)))
        spots = ((bh > 14) & (inner > 0)).astype(np.uint8) * 255
        n, lab, st, _ = cv2.connectedComponentsWithStats(spots)
        small = np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] <= (fw / 25) ** 2])
        if small.any():
            crop = cv2.inpaint(crop, cv2.dilate(small.astype(np.uint8) * 255, np.ones((3, 3), np.uint8)),
                               2, cv2.INPAINT_TELEA)

        # 2) Gaussian tách tần số: làm đều lớp màu (chỉ trộn trong vùng da), giữ 85% kết cấu
        f = crop.astype(np.float32)
        r1 = max(1.2, fw / 90)
        low = cv2.GaussianBlur(f, (0, 0), r1)
        high = f - low
        w = core.astype(np.float32)[..., None] / 255
        num = cv2.GaussianBlur(low * w, (0, 0), r1 * 2.5)
        den = cv2.GaussianBlur(w, (0, 0), r1 * 2.5)[..., None] + 1e-4
        res = num / den + 0.85 * high
        f += smooth * m[..., None] * (res - f)

        # 3) Tông trắng hồng: kéo về đích nhưng giới hạn (không lố)
        labf = cv2.cvtColor(np.clip(f, 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
        sk = core > 0
        Lm, am, bm = (float(np.median(labf[:, :, i][sk])) for i in range(3))
        dL = np.clip(SKIN_L - Lm, 0, 5 * 2.55) * tone
        da = np.clip(SKIN_A - (am - 128), -2, 2.5) * tone
        db = np.clip(SKIN_B - (bm - 128), -3, 2) * tone
        labf[:, :, 0] += dL * m
        labf[:, :, 1] += da * m
        labf[:, :, 2] += db * m
        out[y0:y1, x0:x1] = cv2.cvtColor(np.clip(labf, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
    return out
