"""Bước 1 — Phân tích + lọc ảnh offline bằng OpenCV/MediaPipe (không tốn phí). Điều phối cả lần chạy: pipeline.py."""
import os, re, math
from datetime import datetime
import numpy as np, cv2
from PIL import Image, ImageOps

from .tune import stats, tilt
from .crop import limbs, person_mask, scene
from .faces import detect, expression

EXTS = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp")   # ảnh nhận vào (PNG: ảnh nộp online, ảnh thẻ...)


class Stopped(Exception):
    """Người dùng bấm DỪNG."""


def to_rgb(im):
    """Ảnh bất kỳ -> RGB. Ảnh có nền trong suốt (PNG RGBA/LA/P) được ghép lên nền TRẮNG
    (convert thẳng sẽ ra nền đen/rác ở vùng trong suốt)."""
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.getchannel("A"))
        return bg
    return im.convert("RGB")
def _lap(g):
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def _shot_time(ex):
    t = ex.get_ifd(0x8769).get(36867) or ex.get(306)
    try:
        return datetime.strptime(str(t).strip(), "%Y:%m:%d %H:%M:%S").timestamp()
    except Exception:
        return None


def _hash(g, n=16):
    d = cv2.resize(g, (n + 1, n), interpolation=cv2.INTER_AREA)
    return int("".join("1" if b else "0" for b in (d[:, 1:] > d[:, :-1]).flatten()), 2)


def _obstruct(g):
    """Tỉ lệ khung bị che bởi khối NHÒE có chi tiết, không phải màn hình sáng (người đi ngang, đầu khán giả
    sát máy, vật chắn). Trả về (toàn khung, nửa dưới)."""
    H, W = g.shape
    th, tw = H // 6, W // 8
    blk = [[g[y * th:(y + 1) * th, x * tw:(x + 1) * tw] for x in range(8)] for y in range(6)]
    S = np.array([[_lap(b) for b in row] for row in blk])
    D = np.array([[b.std() for b in row] for row in blk])
    M = np.array([[b.mean() for b in row] for row in blk])
    blur = (S < 0.06 * np.percentile(S, 90)) & (D > 22) & (M < 165)
    return [round(float(blur.mean()), 2), round(float(blur[3:].mean()), 2)]


def analyze(path, work=1600):
    """Đo các chỉ số của 1 ảnh (đọc JPEG ở độ phân giải giảm để chạy nhanh)."""
    r = {"file": os.path.basename(path), "path": path}
    try:
        im = Image.open(path)
        ex = im.getexif()
        r["time"] = _shot_time(ex)
        r["iso"] = ex.get_ifd(0x8769).get(34855)
        im.draft("RGB", (work, work))
        im = to_rgb(ImageOps.exif_transpose(im))
        r["obstruct"] = _obstruct(cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2GRAY))   # đo ở độ phân giải giải mã (~2x)
        im.thumbnail((work, work))
        rgb = np.asarray(im)
        g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        H, W = g.shape
        r["W"], r["H"] = W, H

        full = detect(rgb, full=True)                         # YuNet, lớn -> nhỏ (kèm hướng mặt)
        faces = [f[:5] for f in full]
        r["yaw"] = [round(f[5], 2) for f in full[:30]]
        clear = [f for f in faces if f[2] >= 0.025 * W][:8]  # mặt rõ = chủ thể
        r["nfaces"], r["nclear"] = len(faces), len(clear)
        r["faces"] = [[round(x / W, 4), round(y / H, 4), round(w / W, 4), round(h / H, 4)]
                      for x, y, w, h, _ in faces[:30]]

        # Độ nét: vùng mặt chủ thể (nếu có) và vùng nét nhất của ảnh
        tiles = [_lap(g[y:y + H // 4, x:x + W // 4])
                 for y in range(0, H - H // 4 + 1, H // 4) for x in range(0, W - W // 4 + 1, W // 4)]
        r["sharp_bg"] = round(float(np.percentile(tiles, 90)), 1)
        fs = [_lap(cv2.resize(g[int(y):int(y + h), int(x):int(x + w)], (112, 112), interpolation=cv2.INTER_AREA))
              for x, y, w, h, _ in clear[:4]]
        r["sharp_face"] = round(max(fs), 1) if fs else 0.0

        # Biểu cảm các mặt chủ thể (MediaPipe)
        exs = [expression(rgb, f) for f in clear[:6]]
        main = exs[0] if exs else None
        exs = [e for e in exs if e]
        r["blink_main"] = round(main["blink"], 2) if main else 0.0
        r["closed_ratio"] = round(sum(e["blink"] > 0.5 for e in exs) / len(exs), 2) if exs else 0.0
        r["smile"] = round(float(np.mean([e["smile"] for e in exs])), 2) if exs else 0.0
        r["odd_mouth"] = bool(main and main["jaw"] > 0.55 and main["smile"] < 0.25)
        r["head_cut"] = any(y < 0.01 * H or x <= 1 or x + w >= W - 1 for x, y, w, h, _ in clear[:3])
        r["face_rel"] = round(clear[0][2] / W, 3) if clear else 0.0

        r["L"] = round(float(g.mean()), 1)
        r["hi"] = round(float((g >= 250).mean()), 4)
        r["st"] = stats(rgb, r["faces"])
        r["hands"] = limbs(rgb, r["faces"])
        r["pmask"] = person_mask(rgb, r["faces"])
        r["cast"] = round(math.hypot(r["st"]["a"], r["st"]["b"]), 1)
        r["angle"] = tilt(g)
        r["scene"] = scene(g)
        r["hash"] = _hash(g)
        r["thumb"] = cv2.resize(cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB), (8, 6), interpolation=cv2.INTER_AREA
                                ).astype(np.float32).flatten().tolist()
    except Exception as e:
        r["err"] = str(e)
    return r


def _score(rows, cfg):
    ok = [r for r in rows if "err" not in r]
    if not ok:
        return
    med_face = np.median([r["sharp_face"] for r in ok if r["nclear"]] or [1])
    med_bg = np.median([r["sharp_bg"] for r in ok])
    for r in ok:
        bad, soft, fix = [], [], []
        rel = r["sharp_face"] / med_face if r["nclear"] else r["sharp_bg"] / med_bg
        r["sharp_rel"] = round(float(rel), 2)
        if rel < cfg["blur_rel"] or r["sharp_bg"] < cfg["blur_abs"]:
            bad.append("mờ/out nét")
        if r["blink_main"] > cfg["blink"] or (r["nclear"] >= 2 and r["closed_ratio"] >= 0.4):
            bad.append("nhắm mắt")
        if r["head_cut"]:
            bad.append("cắt mặt/đầu")
        if r["L"] < cfg["too_dark"] or r["L"] > cfg["too_bright"]:
            bad.append("sáng/tối quá mức")
        if r["nclear"] == 0:
            soft.append("không có chủ thể rõ")
        if r["obstruct"][0] >= cfg["obstruct"] or r["obstruct"][1] >= cfg["obstruct_low"]:
            soft.append("người đi ngang/vật che khung")
        if r["odd_mouth"]:
            fix.append("biểu cảm méo/đang nói")
        if r["L"] < cfg["dark"]:
            fix.append("thiếu sáng")
        elif r["L"] > cfg["bright"] or r["hi"] > cfg["clip_hi"]:
            fix.append("cháy sáng")
        if r["cast"] > cfg["cast"]:
            fix.append("ám màu")
        r["bad"], r["soft"], r["fix"] = bad, soft, fix
        r["score"] = round(35 * min(rel, 1.5) / 1.5 + 12 * min(r["nclear"], 5) / 5 + 12 * r["smile"]
                           + 120 * min(r["face_rel"], 0.1) - 10 * r["blink_main"]
                           - 5 * len(fix) - 15 * len(soft) - 40 * len(bad), 1)


def _same(a, b, cfg):
    """Hai ảnh cùng khung hình/khoảnh khắc?"""
    dt = abs(a["time"] - b["time"]) if a["time"] and b["time"] else 0
    if dt > cfg["dup_seconds"]:
        return False
    ham = bin(a["hash"] ^ b["hash"]).count("1")
    diff = float(np.abs(np.array(a["thumb"]) - np.array(b["thumb"])).mean())
    if dt <= cfg["burst_seconds"]:   # chụp liên tiếp vài giây: cùng khoảnh khắc dù người hơi di chuyển
        return ham <= cfg["burst_hamming"] or diff <= cfg["burst_color"]
    return ham <= cfg["dup_hamming"] or diff <= cfg["dup_color"]


def select(rows, cfg, target=None):
    """Chấm điểm, gom ảnh trùng, giữ trong khoảng [min_keep_ratio, max_keep_ratio].
    target = N: giữ ĐÚNG N ảnh tốt nhất (ưu tiên ảnh không lỗi, không trùng; thiếu thì cứu dần ảnh lỗi nhẹ)."""
    _score(rows, cfg)
    ok = sorted((r for r in rows if "err" not in r), key=lambda r: (r["time"] or 0, r["file"]))
    groups = []
    for r in ok:   # so với ảnh đầu & ảnh cuối của nhóm hiện tại
        if groups and (_same(r, groups[-1][-1], cfg) or _same(r, groups[-1][0], cfg)):
            groups[-1].append(r)
        else:
            groups.append([r])
    for gr in groups:
        best = max(gr, key=lambda r: r["score"])
        for r in gr:
            r["dup_of"] = "" if r is best else best["file"]

    for r in rows:
        if "err" in r:
            r["status"], r["reason"] = "LOẠI", "lỗi đọc file: " + r["err"]
        elif r["bad"]:
            r["status"], r["reason"] = "LOẠI", ", ".join(r["bad"])
        elif r["dup_of"]:
            r["status"], r["reason"] = "LOẠI", "trùng khung, giữ " + r["dup_of"]
        elif r["soft"]:
            r["status"], r["reason"] = "LOẠI", ", ".join(r["soft"])
        else:
            r["status"], r["reason"] = "GIỮ", ", ".join("cần chỉnh " + f for f in r["fix"])

    n = len(rows)
    # Ảnh toàn cảnh (không có mặt rõ) nét nhất: giữ vài tấm cho 5W1H (ở đâu, sự kiện gì)
    scenes = sorted((r for r in ok if r["status"] == "LOẠI" and r["soft"] and not r["bad"] and not r["dup_of"]),
                    key=lambda r: -r["sharp_rel"])
    for r in scenes[:max(1, round(cfg["scene_ratio"] * n))]:
        r["status"], r["reason"] = "GIỮ", "ảnh toàn cảnh/bối cảnh"

    kept = sorted((r for r in ok if r["status"] == "GIỮ"), key=lambda r: -r["score"])
    if target:
        return _to_target(rows, ok, kept, target)
    cap = math.ceil(cfg["max_keep_ratio"] * n)
    for r in kept[cap:]:
        r["status"], r["reason"] = "LOẠI", "điểm thấp hơn (vượt giới hạn giữ)"
    need = math.ceil(cfg["min_keep_ratio"] * n) - min(len(kept), cap)
    if need > 0:   # cứu thêm ảnh điểm cao nhất (ưu tiên ảnh không lỗi nặng)
        pool = sorted((r for r in ok if r["status"] == "LOẠI"), key=lambda r: (bool(r["bad"]), -r["score"]))
        for r in pool[:need]:
            r["status"], r["reason"] = "GIỮ (cứu)", r["reason"] + " -> bổ sung đủ tỉ lệ"
    return rows


def _to_target(rows, ok, kept, N):
    """Giữ đúng N ảnh: lấy ảnh đạt chuẩn điểm cao nhất; thiếu thì bổ sung theo thứ tự ít lỗi nhất:
    lỗi nhẹ (không chủ thể/che khung) -> ảnh trùng khung (khác khoảnh khắc nhất) -> lỗi nặng."""
    N = min(N, len(ok))
    for r in kept[N:]:
        r["status"], r["reason"] = "LOẠI", "điểm thấp hơn (đã đủ số lượng yêu cầu)"
    need = N - min(len(kept), N)
    if need > 0:
        tier = lambda r: 0 if (r["soft"] and not r["bad"] and not r["dup_of"]) else 1 if not r["bad"] else 2
        pool = sorted((r for r in ok if r["status"] == "LOẠI"), key=lambda r: (tier(r), -r["score"]))
        for r in pool[:need]:
            r["status"], r["reason"] = "GIỮ (cứu)", r["reason"] + " -> bổ sung đủ số lượng"
    return rows


def safe_name(s):
    return re.sub(r'[<>:"/\\|?*]+', "-", s).strip(" .") or "Su kien"
