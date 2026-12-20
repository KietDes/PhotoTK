"""Bước 2 — Chỉnh ảnh (Photoshop) + crop tỉ lệ + xuất JPG nhẹ mà nét."""
import os, tempfile
from PIL import Image, ImageOps

import numpy as np, cv2
from .tune import load_style, params, crop_box, harmonize
from .retouch import retouch


def save_jpg(img, dst, quality, long_edge=None):
    """Lưu JPEG progressive, tối ưu dung lượng, giữ hồ sơ màu sRGB."""
    icc = img.info.get("icc_profile")
    img = img.convert("RGB")
    if long_edge and max(img.size) > long_edge:
        img.thumbnail((long_edge, long_edge), Image.LANCZOS)
    # 4:4:4 = không giảm độ phân giải màu -> viền áo xanh/vàng, chữ, mắt không bị nhòe
    img.save(dst, "JPEG", quality=quality, optimize=True, progressive=True, subsampling="4:4:4", icc_profile=icc)


def sharpen(rgb, amount=0.45, sigma=0.9, thr=2.0):
    """Làm nét đầu ra (sau khi thu nhỏ + retouch) chỉ trên độ sáng; bỏ qua chênh lệch rất nhỏ (nhiễu, vân da mịn)
    -> ảnh trong, không "out nét", không sinh hạt hay viền màu."""
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    L = lab[..., 0]
    d = L - cv2.GaussianBlur(L, (0, 0), sigma)
    d = np.sign(d) * np.maximum(np.abs(d) - thr, 0)
    lab[..., 0] = L + amount * d
    return cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)


def film(rgb, F, seed=0):
    """Hậu kỳ màu film: nâng điểm đen (đen bạc), vùng sáng mềm, giảm bão hòa, split toning
    (bóng đổ xanh ngọc, vùng sáng cam nhẹ), hạt film mịn theo độ sáng."""
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    L = lab[..., 0] / 255
    L = F["fade"] + L * (1 - F["fade"] - F["soft_hi"])
    t = np.clip(L, 0, 1)
    sh, hi = (1 - t) ** 2, t ** 2
    a, b = (lab[..., 1] - 128) * F["sat"], (lab[..., 2] - 128) * F["sat"]
    a += sh * F["shadow_ab"][0] + hi * F["high_ab"][0]
    b += sh * F["shadow_ab"][1] + hi * F["high_ab"][1]
    rng = np.random.default_rng(seed)
    g = cv2.GaussianBlur(rng.normal(0, 1, L.shape).astype(np.float32), (0, 0), 0.7)
    L = L * 255 + g * F["grain"] * (0.4 + 0.6 * 4 * t * (1 - t))   # hạt rõ ở trung tính, ít ở đen/trắng
    out = np.dstack([L, a + 128, b + 128])
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)


def edit_all(kept, dest, cfg, progress, log, stop=None):
    """Chỉnh và xuất các ảnh được giữ theo kiểu chỉnh cfg["style"]. Ghi kết quả vào từng dòng (ratio, acr, out)."""
    from .styles import get
    P = get(cfg.get("style"))
    log(f"Kiểu chỉnh: {P['label']}")
    style = load_style()
    tif = os.path.join(tempfile.gettempdir(), f"phototk_{os.getpid()}.tif")   # file tạm duy nhất, xóa khi xong
    ps = None
    only = cfg.get("retouch_only")
    if only:
        log("Chế độ CHỈ RETOUCH: giữ nguyên màu và khung hình gốc, chỉ làm da/mụn/răng.")
    if cfg["use_photoshop"] and not only:
        try:
            from .ps import Photoshop
            ps = Photoshop()
            log("Photoshop " + str(ps.connect()))
        except Exception as e:
            log(f"KHÔNG kết nối được Photoshop ({e}) -> chỉ crop/resize, không chỉnh màu.")
            ps = None
    for r in kept:   # thông số riêng từng ảnh, rồi đồng đều theo cảnh
        r["acr"] = {} if only else params(r["st"], style, r.get("iso"), cfg["edit_strength"], P)
    if not only:
        log(f"Đồng đều màu theo {harmonize(kept)} cảnh.")
    from .filter import to_rgb
    stop = stop or (lambda: False)
    used, done = set(), 0
    for i, r in enumerate(kept, 1):
        if stop():
            for x in kept[i - 1:]:
                x["reason"] = (x.get("reason", "") + " | CHƯA CHỈNH (đã bấm Dừng)").strip(" |")
            log(f"Đã dừng theo yêu cầu: chỉnh xong {done}/{len(kept)} ảnh.")
            break
        stem = os.path.splitext(r["file"])[0]
        name = stem + ".jpg"
        if name.lower() in used:       # vd. IMG_1.jpg và IMG_1.png cùng thư mục -> không ghi đè nhau
            name = f"{stem}_{os.path.splitext(r['file'])[1].lstrip('.').lower()}.jpg"
        used.add(name.lower())
        out = os.path.join(dest, name)
        ratio, box = crop_box(r["W"], r["H"], r["faces"], hands=r.get("hands", ()))
        acr = r["acr"]
        r.update(ratio=ratio, angle_fix=r["angle"])
        try:
            if only:
                with Image.open(r["path"]) as im:
                    icc = im.info.get("icc_profile")
                    im = to_rgb(ImageOps.exif_transpose(im))
                    if max(im.size) > cfg["long_edge"]:
                        im.thumbnail((cfg["long_edge"], cfg["long_edge"]), Image.LANCZOS)
                    rgb = retouch(np.asarray(im), P["smooth"] * cfg["skin_smooth"] / 0.65, 0.0)
                    im2 = Image.fromarray(sharpen(rgb, 0.35))
                    im2.info["icc_profile"] = icc
                    save_jpg(im2, out, cfg["jpeg_quality"])
                r.update(ratio="gốc", angle_fix=0)
            elif ps:
                ps.edit(os.path.abspath(r["path"]), tif, r["angle"], box, acr, cfg["long_edge"])
                with Image.open(tif) as im:
                    icc = im.info.get("icc_profile")
                    rgb = retouch(np.asarray(im.convert("RGB")), P["smooth"] * cfg["skin_smooth"] / 0.65,
                                  P["tone"] * cfg["skin_tone"] / 0.85, P["skin"], P["max_dl"], P["max_db"])
                    rgb = sharpen(rgb)
                    if P["film"]:
                        rgb = film(rgb, P["film"], i)
                    im2 = Image.fromarray(rgb)
                    im2.info["icc_profile"] = icc
                    save_jpg(im2, out, cfg["jpeg_quality"])
            else:
                with Image.open(r["path"]) as im:
                    im = to_rgb(ImageOps.exif_transpose(im))
                    w, h = im.size
                    im = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
                    save_jpg(im, out, cfg["jpeg_quality"], cfg["long_edge"])
            r["out_kb"] = round(os.path.getsize(out) / 1024)
            done += 1
        except Exception as e:
            r["reason"] = (r.get("reason", "") + f" | LỖI CHỈNH: {e}").strip(" |")
            log(f"Lỗi {r['file']}: {e}")
        progress(i, len(kept), f"Chỉnh {r['file']}")
    try:
        os.remove(tif)
    except OSError:
        pass
    return done
