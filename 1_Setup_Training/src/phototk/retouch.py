"""Retouch da tự nhiên: chỉ tác động vùng DA THẬT trên mặt (theo 478 điểm mốc MediaPipe),
tránh mắt, lông mày, môi, tóc mái, viền mặt -> không biến dạng, không mất chi tiết.
1) xóa mụn nhỏ  2) làm mịn Gaussian tách tần số (giữ kết cấu)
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


def retouch(rgb, smooth=0.5, tone=1.0, skin=(72, 13, 9), max_dl=4, max_db=3):
    out = rgb.copy()
    H, W = rgb.shape[:2]
    faces_done = []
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

        out[y0:y1, x0:x1] = np.clip(f, 0, 255).astype(np.uint8)
        # đo màu da mặt (sau làm mịn) để nhận vùng da cùng người
        labc = cv2.cvtColor(out[y0:y1, x0:x1], cv2.COLOR_RGB2LAB).astype(np.float32)
        sk = core > 0
        faces_done.append((face, [float(np.median(labc[:, :, i][sk])) for i in range(3)]))
    faces_done = [(f[:4], (Lm * 100 / 255, am - 128, bm - 128)) for f, (Lm, am, bm) in faces_done]
    return _tone(out, faces_done, tone, skin, max_dl, max_db)


def _tone(img, faces, tone, skin, max_dl, max_db):
    """Đưa da về tông đích `skin` (L*, a*, b*). Không có mép cứng ở bất kỳ đâu:
    - vùng ảnh hưởng của mỗi người = hình bầu dục mềm (đầu + thân), tính ở độ phân giải thấp rồi phóng to mượt;
    - mặt nạ màu da = độ gần màu da mặt của chính người đó, làm mờ rộng -> không loang lổ theo râu/bóng tối;
    - nhiều người đứng sát nhau: lượng chỉnh được trộn theo trọng số -> không có vệt/sọc giữa mặt."""
    if tone <= 0 or not faces:
        return img
    H, W = img.shape[:2]
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(np.float32)
    L, a, b = lab[..., 0] / 2.55, lab[..., 1] - 128, lab[..., 2] - 128
    k = 8                                                    # lưới thô 1/8 để tính vùng ảnh hưởng
    gy, gx = np.mgrid[0:H:k, 0:W:k].astype(np.float32)
    acc_w = np.zeros(L.shape, np.float32)
    acc = [np.zeros(L.shape, np.float32) for _ in range(3)]
    for (x, y, fw, fh), (Lm, am, bm) in faces:
        cx, cy = x + fw / 2, y + fh / 2
        # bầu dục: rộng ~1.6 mặt mỗi bên, kéo xuống thân ~5 mặt, lên trên ~0.8 mặt
        dy = np.where(gy < cy, (gy - cy) / (0.8 * fh), (gy - cy) / (5.0 * fh))
        sp = np.exp(-(((gx - cx) / (1.6 * fw)) ** 2 + dy ** 2) * 1.2)
        sp = cv2.resize(sp, (W, H), interpolation=cv2.INTER_LINEAR)
        d = np.hypot(a - am, (b - bm) * 0.8)
        col = np.exp(-(d / 12.0) ** 2) * np.clip((L - (Lm - 40)) / 15, 0, 1)
        col *= (cv2.GaussianBlur(_skin_color(img).astype(np.float32) / 255, (0, 0), 2) > 0.15)
        col = cv2.GaussianBlur(col.astype(np.float32), (0, 0), max(4.0, fw / 6))
        w = sp * col
        dL = float(np.clip(skin[0] - Lm, 0, max_dl)) * tone
        da = float(np.clip(skin[1] - am, -3, 3)) * tone
        db = float(np.clip(skin[2] - bm, -max_db, 1.5)) * tone
        for c, v in zip(acc, (dL, da, db)):
            c += w * v
        acc_w += w
    norm = np.maximum(acc_w, 1e-4)
    amt = np.minimum(acc_w, 1.0)                            # trộn mượt giữa nhiều người
    sL, sa, sb = (c / norm * amt for c in acc)
    gain = np.clip(L / 70.0, 0.5, 1.1)                       # vùng tối nâng ít hơn -> giữ khối sáng-tối
    lab[..., 0] = np.minimum(L + sL * gain, np.maximum(L, 93)) * 2.55
    lab[..., 1] += sa
    lab[..., 2] += sb
    return cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
