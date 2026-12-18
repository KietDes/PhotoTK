"""Làm đẹp da vừa phải: xóa mụn nhỏ, làm mịn giữ kết cấu, tông da trắng hồng. Chỉ tác động vùng da trên mặt/cổ."""
import numpy as np, cv2

from .faces import detect, skin_mask


def retouch(rgb, smooth=0.5, tone=1.0):
    out = rgb.copy()
    H, W = rgb.shape[:2]
    for x, y, fw, fh, _ in detect(rgb, min_rel=0.02)[:12]:
        if fw < 48:
            continue
        # vùng mặt + cổ
        x0, y0 = int(max(0, x - 0.35 * fw)), int(max(0, y - 0.45 * fh))
        x1, y1 = int(min(W, x + 1.35 * fw)), int(min(H, y + 1.7 * fh))
        crop = out[y0:y1, x0:x1]
        skin = skin_mask(crop.copy(), (0, 0, x1 - x0, y1 - y0))
        if skin.mean() < 10:
            continue
        # 1) Xóa mụn/đốm nhỏ: điểm tối nhỏ hơn hẳn vùng da xung quanh
        L = cv2.cvtColor(crop, cv2.COLOR_RGB2LAB)[:, :, 0]
        k = max(5, int(fw / 16) | 1)
        bh = cv2.morphologyEx(L, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        spots = ((bh > 12) & (skin > 0)).astype(np.uint8) * 255
        n, lab, st, _ = cv2.connectedComponentsWithStats(spots)
        keep = np.zeros_like(spots)
        amax = (fw / 14) ** 2
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] <= amax:
                keep[lab == i] = 255
        if keep.any():
            keep = cv2.dilate(keep, np.ones((3, 3), np.uint8))
            crop = cv2.inpaint(crop, keep, 3, cv2.INPAINT_TELEA)
        # 2) Làm mịn kiểu Gaussian tách tần số (như Photoshop): lớp màu (low) làm mịn,
        #    lớp kết cấu (high) giữ lại phần lớn để da mịn mà không bệt
        f = crop.astype(np.float32)
        r1 = max(1.5, fw / 60)                       # bán kính tách lớp kết cấu
        low = cv2.GaussianBlur(f, (0, 0), r1)
        high = f - low
        low_s = cv2.GaussianBlur(low, (0, 0), r1 * 2.5)   # làm đều tông/vết loang trên lớp màu
        res = low_s + 0.7 * high                     # giữ 70% kết cấu lỗ chân lông
        m = cv2.GaussianBlur(skin.astype(np.float32) / 255, (0, 0), max(2, fw / 40))[..., None]
        f += smooth * m * (res - f)
        # 3) Tông da trắng hồng: sáng hơn chút, bớt vàng, thêm chút hồng
        lab = cv2.cvtColor(np.clip(f, 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
        lab[:, :, 0] += 6 * tone * m[..., 0]
        lab[:, :, 2] -= 3 * tone * m[..., 0]
        lab[:, :, 1] += 1.2 * tone * m[..., 0]
        out[y0:y1, x0:x1] = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
    return out
