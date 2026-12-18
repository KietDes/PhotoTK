"""Bước 2 — Chỉnh ảnh (Photoshop) + crop tỉ lệ + xuất JPG nhẹ mà nét."""
import os, tempfile
from PIL import Image, ImageOps

import numpy as np
from .tune import load_style, params, crop_box, harmonize
from .retouch import retouch


def save_jpg(img, dst, quality, long_edge=None):
    """Lưu JPEG progressive, tối ưu dung lượng, giữ hồ sơ màu sRGB."""
    icc = img.info.get("icc_profile")
    img = img.convert("RGB")
    if long_edge and max(img.size) > long_edge:
        img.thumbnail((long_edge, long_edge), Image.LANCZOS)
    img.save(dst, "JPEG", quality=quality, optimize=True, progressive=True, subsampling="4:2:0", icc_profile=icc)


def edit_all(kept, dest, cfg, progress, log):
    """Chỉnh và xuất các ảnh được giữ. Ghi kết quả vào từng dòng (ratio, acr, out)."""
    style = load_style()
    tif = os.path.join(tempfile.gettempdir(), f"phototk_{os.getpid()}.tif")   # file tạm duy nhất, xóa khi xong
    ps = None
    if cfg["use_photoshop"]:
        try:
            from .ps import Photoshop
            ps = Photoshop()
            log("Photoshop " + str(ps.connect()))
        except Exception as e:
            log(f"KHÔNG kết nối được Photoshop ({e}) -> chỉ crop/resize, không chỉnh màu.")
            ps = None
    for r in kept:   # thông số riêng từng ảnh, rồi đồng đều theo cảnh
        r["acr"] = params(r["st"], style, r.get("iso"), cfg["edit_strength"])
    log(f"Đồng đều màu theo {harmonize(kept)} cảnh.")
    for i, r in enumerate(kept, 1):
        name = os.path.splitext(r["file"])[0] + ".jpg"
        out = os.path.join(dest, name)
        ratio, box = crop_box(r["W"], r["H"], r["faces"])
        acr = r["acr"]
        r.update(ratio=ratio, angle_fix=r["angle"])
        try:
            if ps:
                ps.edit(os.path.abspath(r["path"]), tif, r["angle"], box, acr, cfg["long_edge"])
                with Image.open(tif) as im:
                    icc = im.info.get("icc_profile")
                    rgb = retouch(np.asarray(im.convert("RGB")), cfg["skin_smooth"], cfg["skin_tone"])
                    im2 = Image.fromarray(rgb)
                    im2.info["icc_profile"] = icc
                    save_jpg(im2, out, cfg["jpeg_quality"])
            else:
                with Image.open(r["path"]) as im:
                    im = ImageOps.exif_transpose(im)
                    w, h = im.size
                    im = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
                    save_jpg(im, out, cfg["jpeg_quality"], cfg["long_edge"])
            r["out_kb"] = round(os.path.getsize(out) / 1024)
        except Exception as e:
            r["reason"] = (r.get("reason", "") + f" | LỖI CHỈNH: {e}").strip(" |")
            log(f"Lỗi {r['file']}: {e}")
        progress(i, len(kept), f"Chỉnh {r['file']}")
    try:
        os.remove(tif)
    except OSError:
        pass
