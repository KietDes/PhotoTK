"""Bước 2 — Chỉnh và xuất từng ảnh theo các MODULE người dùng tích chọn (độc lập nhau):
  color   : cân bằng sáng + cân trắng (Photoshop Camera Raw) -> đo lại, bù phần lệch -> lớp màu của kiểu chỉnh
  crop    : xoay thẳng + crop đúng tỉ lệ theo bố cục (không bao giờ kéo dãn)
  retouch : mụn, da, răng (giữ vân da)
Xuất JPG hoặc PNG, mặc định GIỮ NGUYÊN số pixel của ảnh (không thu nhỏ), mã hóa đúng 1 lần."""
import os, time, shutil, tempfile
from PIL import Image, ImageOps

import numpy as np, cv2
from .tune import load_style, params, harmonize, finish
from .look import skin_look, adjust, is_neutral, pick_hard, blend, features, hardness, SLIDERS, NEUTRAL
from .crop import crop_box, safe_angle, pixel_rect, out_size, RATIOS, FULL
from .retouch import retouch

Image.MAX_IMAGE_PIXELS = 250_000_000      # ảnh 60-100MP là bình thường với máy ảnh mới


def sharpen(rgb, amount=0.45, sigma=0.9, thr=2.0):
    """Làm nét SAU KHI THU NHỎ, chỉ trên độ sáng; bỏ qua chênh lệch rất nhỏ (nhiễu, vân da mịn)
    -> ảnh trong, không sinh hạt hay viền màu. Ảnh giữ nguyên pixel thì không cần bước này."""
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    L = lab[..., 0]
    d = L - cv2.GaussianBlur(L, (0, 0), sigma)
    d = np.sign(d) * np.maximum(np.abs(d) - thr, 0)
    lab[..., 0] = L + amount * d
    return cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)


def film(rgb, F, seed=0):
    """Lớp màu film: nâng điểm đen (đen bạc), vùng sáng mềm, giảm bão hòa, split toning
    (bóng đổ xanh ngọc, vùng sáng cam nhẹ), hạt film mịn theo độ sáng. Xử lý theo dải để nhẹ bộ nhớ."""
    out = np.empty_like(rgb)
    rng = np.random.default_rng(seed)
    for y0 in range(0, rgb.shape[0], 1024):
        part = rgb[y0:y0 + 1024]
        lab = cv2.cvtColor(part, cv2.COLOR_RGB2LAB).astype(np.float32)
        L = lab[..., 0] / 255
        L = F["fade"] + L * (1 - F["fade"] - F["soft_hi"])
        t = np.clip(L, 0, 1)
        sh, hi = (1 - t) ** 2, t ** 2
        a, b = (lab[..., 1] - 128) * F["sat"], (lab[..., 2] - 128) * F["sat"]
        a += sh * F["shadow_ab"][0] + hi * F["high_ab"][0]
        b += sh * F["shadow_ab"][1] + hi * F["high_ab"][1]
        g = cv2.GaussianBlur(rng.normal(0, 1, L.shape).astype(np.float32), (0, 0), 0.7)
        L = L * 255 + g * F["grain"] * (0.4 + 0.6 * 4 * t * (1 - t))   # hạt rõ ở trung tính, ít ở đen/trắng
        out[y0:y0 + 1024] = cv2.cvtColor(np.clip(np.dstack([L, a + 128, b + 128]), 0, 255).astype(np.uint8),
                                         cv2.COLOR_LAB2RGB)
    return out


def read_meta(path):
    """(hồ sơ màu ICC, EXIF đã đặt lại chiều xoay) của ảnh gốc để gắn vào ảnh xuất. Lỗi -> (None, None)."""
    try:
        with Image.open(path) as im:
            icc = im.info.get("icc_profile")
            ex = im.getexif()
            if len(ex):
                ex[0x0112] = 1                      # ảnh xuất đã xoay đúng chiều
                return icc, ex.tobytes()
            return icc, None
    except Exception:
        return None, None


def load_rgb(path):
    """Ảnh gốc -> mảng RGB đủ pixel (đã xoay theo EXIF, nền trong suốt ghép lên trắng)."""
    from .filter import to_rgb
    with Image.open(path) as im:
        return np.asarray(to_rgb(ImageOps.exif_transpose(im)))


def geometry(rgb, angle, box, ratio):
    """Xoay thẳng + crop bằng Python (dùng khi không qua Photoshop). Crop là CẮT pixel, không co dãn;
    khung đúng tỉ lệ chuẩn tuyệt đối (pixel_rect)."""
    H, W = rgb.shape[:2]
    k = 1.0
    cx, cy = (box[0] + box[2]) / 2 * W, (box[1] + box[3]) / 2 * H
    if angle:
        M = cv2.getRotationMatrix2D((W / 2, H / 2), angle, 1.0)
        rgb = cv2.warpAffine(rgb, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        cx, cy = M[0, 0] * cx + M[0, 1] * cy + M[0, 2], M[1, 0] * cx + M[1, 1] * cy + M[1, 2]
        t = abs(angle) * np.pi / 180
        k = 1 / (np.cos(t) + max(W / H, H / W) * np.sin(t))       # co khung vào để không lộ góc trống sau xoay
    bw, bh = (box[2] - box[0]) * k, (box[3] - box[1]) * k
    nb = [cx / W - bw / 2, cy / H - bh / 2, cx / W + bw / 2, cy / H + bh / 2]
    x, y, w, h = pixel_rect(W, H, nb, ratio)
    if (x, y, w, h) == (0, 0, W, H):
        return rgb
    return np.ascontiguousarray(rgb[y:y + h, x:x + w])


def resize(rgb, long_edge):
    """Thu nhỏ theo MỘT hệ số (giữ đúng tỉ lệ). Trả về (ảnh, đã thu nhỏ?)."""
    h, w = rgb.shape[:2]
    nw, nh = out_size(w, h, long_edge)
    if (nw, nh) == (w, h):
        return rgb, False
    return cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA), True


def save_image(rgb, dst, fmt, quality, icc=None, exif=None):
    """Ghi JPG (4:4:4, progressive, tối ưu) hoặc PNG (không mất dữ liệu). File hỏng dở dang sẽ bị xóa."""
    im = Image.fromarray(rgb)
    kw = {"icc_profile": icc} if icc else {}
    try:
        for attempt in (0, 1):
            try:
                if exif and not attempt:
                    kw["exif"] = exif
                else:
                    kw.pop("exif", None)
                if fmt == "png":
                    im.save(dst, "PNG", compress_level=3, **kw)
                else:
                    im.save(dst, "JPEG", quality=quality, optimize=True, progressive=True, subsampling=0, **kw)
                return
            except Exception:
                if attempt or "exif" not in kw:        # EXIF lạ làm hỏng việc ghi -> ghi lại không kèm EXIF
                    raise
    except Exception:
        try:
            os.remove(dst)
        except OSError:
            pass
        raise


def _names(kept, fmt):
    """Tên file xuất không trùng nhau (IMG_1.jpg và IMG_1.png cùng thư mục -> IMG_1 + IMG_1_png)."""
    used, out = set(), []
    for r in kept:
        stem, ext = os.path.splitext(r["file"])
        name = f"{stem}.{fmt}"
        if name.lower() in used:
            name = f"{stem}_{ext.lstrip('.').lower()}.{fmt}"
        n = 2
        while name.lower() in used:
            name = f"{stem}_{n}.{fmt}"
            n += 1
        used.add(name.lower())
        out.append(name)
    return out


PREVIEW = 1100   # cạnh dài ảnh xem trước ở chế độ chỉnh mẫu


def _develop(r, P, cfg, crop, color, ps, tif, size, steps):
    """Hình học (xoay thẳng + crop) + cân bằng sáng/màu cho MỘT ảnh — dùng chung cho xuất thật và ảnh xem trước,
    nên cái thấy khi chỉnh mẫu chính là cái sẽ xuất. Trả về (rgb, icc, exif, đã_thu_nhỏ)."""
    if crop:
        ratio, box, comp = crop_box(r["W"], r["H"], r["faces"], hands=r.get("hands", ()),
                                    pmask=r.get("pmask"), yaw=r.get("yaw", ()), scene=r.get("scene"))
        angle = safe_angle(r["angle"], box, r["W"], r["H"], r["faces"])
    else:
        ratio, box, angle, comp = "gốc", list(FULL), 0, ""
    r.update(ratio=ratio, angle_fix=angle, comp=comp)
    icc, exif = read_meta(r["path"])
    resized = False
    if color and ps:
        a = r["acr"]
        ps.edit(os.path.abspath(r["path"]), tif, angle, box if crop else None, a, size, RATIOS.get(ratio))
        with Image.open(tif) as im:
            icc = im.info.get("icc_profile") or icc
            rgb = np.asarray(im.convert("RGB"))
        resized = bool(size) and max(rgb.shape[:2]) == size      # Photoshop đã thu nhỏ về đúng cạnh dài
        steps.append(f"Photoshop: sáng {a['Ex12']:+.2f}EV, vùng sáng {a['Hi12']}, vùng tối +{a['Sh12']}, "
                     f"nhiệt độ {a['Temp']:+d}, tint {a['Tint']:+d}")
    else:
        rgb = load_rgb(r["path"])
        if crop:
            rgb = geometry(rgb, angle, box, ratio)
        rgb, resized = resize(rgb, size)
    if crop:
        steps.append(f"crop {ratio}, bố cục {comp}" + (f", xoay thẳng {angle:+.1f}°" if angle else ""))
    if color:
        rgb, b = finish(rgb, P, cap=10.0 if ps else 16.0, wb_cap=4.5 if ps else 7.0)
        r["bal"] = b
        what = "sáng mặt" if b["key"] == "Lface" else "sáng chung"
        steps.append(f"cân bằng: {what} {b['before']:.0f}→{b['after']:.0f} (đích {b['goal']:.0f})")
    return rgb, icc, exif, resized


def _warm(r, P):
    return P["wb"] < 1 and r.get("st", {}).get("b", 0) > 4          # kiểu giữ ánh đèn vàng (buổi tối)


def _why_hard(r, P):
    st = r["st"]
    Lf, out = st.get("Lface"), []
    if Lf is not None:
        if Lf < P["Lface"] - 8:
            out.append("mặt tối")
        elif Lf > P["Lface"] + 10:
            out.append("mặt quá sáng")
        if st["Lmed"] - Lf > 12:
            out.append("ngược sáng")
    else:
        out.append("không có mặt để đo")
    if (st.get("a", 0) ** 2 + st.get("b", 0) ** 2) ** 0.5 > 5:
        out.append("ám màu nặng")
    if st.get("clip", 0) > 0.04:
        out.append("có vùng cháy sáng")
    if (r.get("iso") or 0) >= 3200:
        out.append("ISO cao")
    return ", ".join(out) or "ánh sáng khác các ảnh còn lại"


def _samples(kept, P, cfg, crop, ps, tif, tuner, log, wait):
    """Chế độ CHỈNH MẪU: dựng bản xem trước của 5 ảnh khó nhất (đã cân bằng tự động), đưa cho chủ dự án kéo thanh chỉnh.
    Trả về danh sách [(đặc trưng, thông số)] để áp cho cả lô; [] nếu bỏ qua."""
    idx = pick_hard(kept, P, 5)
    log(f"CHỈNH MẪU — chọn {len(idx)} ảnh khó nhất, mỗi ảnh một kiểu ánh sáng khác nhau, dựng bản xem trước…")
    cases = []
    for n, j in enumerate(idx, 1):
        if wait():
            return None
        r = kept[j]
        try:
            pre = _develop(r, P, cfg, crop, True, ps, tif, PREVIEW, [])[0]
            if max(pre.shape[:2]) > PREVIEW:
                pre = resize(pre, PREVIEW)[0]
            full = skin_look(pre, P, warm=_warm(r, P))[0]
        except Exception as e:
            log(f"  ✖ {r['file']}: không dựng được bản xem trước ({e}) — bỏ qua ảnh mẫu này.")
            continue
        why = _why_hard(r, P)
        log(f"  Mẫu {n}: {r['file']} — {why}")
        cases.append({"row": j, "file": r["file"], "why": why, "pre": pre, "full": full, "film": P["film"]})
    if not cases:
        return []
    log("Đang chờ bạn chỉnh mẫu trong cửa sổ vừa mở…")
    res = tuner(cases)
    if res == "stop":
        return None
    if not res:
        log("Bỏ qua chỉnh mẫu: app tự chỉnh toàn bộ.")
        return []
    out = []
    for c, adj in zip(cases, res):
        kept[c["row"]]["adj"] = dict(adj)
        out.append((features(kept[c["row"]]), dict(adj)))
        diff = [f"{lb.split(' (')[0]} {adj[k] - d:+.0f}" for k, lb, _, _, d in SLIDERS if abs(adj.get(k, d) - d) >= 0.5]
        log(f"  Mẫu {c['file']}: " + (", ".join(diff) or "giữ nguyên bản tự động"))
    log(f"Đã nhận {len(out)} ảnh mẫu — áp cho cả lô theo độ giống nhau về ánh sáng.")
    return out


def edit_all(kept, dest, cfg, opt, progress, log, wait=None, tuner=None):
    """Chỉnh và xuất các ảnh được giữ. opt: color/crop/retouch/sample (bool), fmt ("jpg"/"png"), size (0 = giữ nguyên pixel).
    wait(): gọi giữa các ảnh — chờ khi đang Tạm dừng, trả True nếu người dùng bấm Hủy.
    tuner(cases): mở giao diện chỉnh mẫu, trả danh sách thông số / None (bỏ qua) / "stop" (hủy).
    Thứ tự trên mỗi ảnh: crop bố cục → CÂN BẰNG sáng + cân trắng → LỚP MÀU (liều tự điều tiết) → thanh chỉnh mẫu
    → retouch da → lưu. Ghi kết quả vào từng dòng (ratio, comp, acr, out_px, out_kb, steps). Trả về số ảnh đã xuất."""
    from .styles import get
    P = get(cfg.get("style"))
    wait = wait or (lambda: False)
    color, crop, do_ret = bool(opt["color"]), bool(opt["crop"]), bool(opt["retouch"])
    fmt, size = opt["fmt"], int(opt["size"] or 0)
    quality = cfg["jpeg_quality"]
    tif = os.path.join(tempfile.gettempdir(), f"phototk_{os.getpid()}.tif")   # file tạm duy nhất, xóa khi xong
    ps = None
    samples = []
    if color:
        log(f"Kiểu màu: {P['label']}")
        if cfg["use_photoshop"]:
            try:
                from .ps import Photoshop
                log("Đang kết nối Adobe Photoshop (lần đầu mở có thể mất 30 giây)…")
                ps = Photoshop()
                log("Photoshop " + str(ps.connect()) + " đã sẵn sàng.")
            except Exception as e:
                log(f"⚠ KHÔNG dùng được Photoshop ({e}). Vẫn cân bằng sáng/màu bằng bộ dự phòng của app "
                    f"(kém tinh hơn Camera Raw) — nên mở Photoshop rồi chạy lại.")
                ps = None
        style = load_style()
        for r in kept:   # thông số riêng từng ảnh, rồi đồng đều theo cảnh
            r["acr"] = params(r["st"], style, r.get("iso"), cfg["edit_strength"], P)
        log(f"Đã tính thông số cho {len(kept)} ảnh, đồng đều theo {harmonize(kept)} cảnh (ảnh cùng cảnh dùng chung cân trắng).")
        if opt.get("sample") and tuner and kept:
            samples = _samples(kept, P, cfg, crop, ps, tif, tuner, log, wait)
            if samples is None:
                for x in kept:
                    x["reason"] = (x.get("reason", "") + " | CHƯA CHỈNH (đã bấm Hủy)").strip(" |")
                log("■ Đã hủy ở bước chỉnh mẫu: chưa xuất ảnh nào.")
                try:
                    os.remove(tif)
                except OSError:
                    pass
                return 0
    else:
        for r in kept:
            r["acr"] = {}
        if opt.get("sample"):
            log("Bỏ qua chỉnh mẫu vì không tích \"Cân bằng sáng + màu\".")
    plan = [n for n, on in (("crop bố cục", crop), ("cân bằng sáng", color), ("lớp màu", color), ("retouch da", do_ret)) if on]
    log(f"Việc làm trên mỗi ảnh: {' → '.join(plan) or 'chỉ chép ảnh đã lọc'} → xuất {fmt.upper()}, "
        + ("giữ nguyên số pixel." if not size else f"cạnh dài tối đa {size}px."))
    names = _names(kept, fmt)
    done, total, t_all = 0, len(kept), time.time()
    for i, (r, name) in enumerate(zip(kept, names), 1):
        if wait():
            for x in kept[i - 1:]:
                x["reason"] = (x.get("reason", "") + " | CHƯA CHỈNH (đã bấm Hủy)").strip(" |")
            log(f"■ Đã hủy theo yêu cầu: xuất xong {done}/{total} ảnh, các ảnh đã xong vẫn được giữ.")
            break
        t0 = time.time()
        out = os.path.join(dest, name)
        steps = []
        progress(i - 1, total, f"Đang chỉnh {r['file']}")
        try:
            ext = os.path.splitext(r["file"])[1].lower().lstrip(".").replace("jpeg", "jpg")
            if not (color or crop or do_ret) and not size and ext == fmt:
                shutil.copy2(r["path"], out)                # chỉ lọc: chép nguyên file gốc, không nén lại
                steps.append("chép nguyên bản")
                r.update(ratio="gốc", angle_fix=0)
            else:
                rgb, icc, exif, resized = _develop(r, P, cfg, crop, color, ps, tif, size, steps)
                if not (color or crop or do_ret):
                    steps.append(f"đổi sang {fmt.upper()}" + (f", thu về {size}px" if resized else ""))
                if color:
                    adj = r.get("adj") or (blend(samples, r) if samples else NEUTRAL)
                    r["adj"] = adj
                    m = float(adj.get("look", 100)) / 100
                    rgb, lk = skin_look(rgb, P, mult=m, warm=_warm(r, P))
                    if lk["n"]:
                        steps.append(f"lớp màu da: {lk['n']} người, dịch {lk['move']:.1f} đơn vị màu"
                                     + (f" ({lk['why']})" if lk["why"] else ""))
                    else:
                        steps.append("lớp màu da: không có mặt đủ lớn")
                    if not is_neutral(adj) or abs(m - 1) > 0.005:
                        rgb = adjust(rgb, adj)
                        steps.append("theo mẫu: " + ", ".join(f"{lb.split(' (')[0]} {adj[k] - d:+.0f}"
                                                               for k, lb, _, _, d in SLIDERS if abs(adj.get(k, d) - d) >= 0.5))
                if do_ret:
                    rgb, nf = retouch(rgb, P["smooth"] * cfg["skin_smooth"] / 0.65)
                    steps.append(f"retouch {nf} mặt" if nf else "retouch: không có mặt đủ lớn")
                if resized:
                    rgb = sharpen(rgb)
                if color and P["film"]:
                    rgb = film(rgb, P["film"], i)
                    steps.append("lớp màu film")
                save_image(rgb, out, fmt, quality, icc, exif)
                r["out_px"] = f"{rgb.shape[1]}x{rgb.shape[0]}"
                del rgb
            kb = os.path.getsize(out) / 1024
            r["out_kb"] = round(kb)
            r["out_name"] = name
            done += 1
            size_txt = f"{kb / 1024:.1f}MB" if kb >= 1024 else f"{kb:.0f}KB"
            log(f"[{i}/{total}] {r['file']}: " + " → ".join(steps) + f" → lưu {name} {r.get('out_px', '')} {size_txt} "
                f"({time.time() - t0:.1f}s)")
        except Exception as e:
            r["reason"] = (r.get("reason", "") + f" | LỖI CHỈNH: {e}").strip(" |")
            log(f"[{i}/{total}] ✖ {r['file']}: LỖI — {e} (bỏ qua ảnh này, làm tiếp)")
        r["steps"] = " > ".join(steps)
        progress(i, total, f"Đã chỉnh {r['file']}")
    try:
        os.remove(tif)
    except OSError:
        pass
    if done:
        log(f"Chỉnh xong {done}/{total} ảnh trong {time.time() - t_all:.0f} giây "
            f"(trung bình {(time.time() - t_all) / max(done, 1):.1f}s/ảnh).")
    return done
