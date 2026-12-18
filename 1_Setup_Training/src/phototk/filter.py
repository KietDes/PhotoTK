"""Bước 1 — Lọc ảnh offline bằng OpenCV (không tốn phí)."""
import os, re, csv, math
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
import numpy as np, cv2
from PIL import Image, ImageOps

from . import ROOT, load_config
from .tune import stats, tilt

EXTS = (".jpg", ".jpeg")
_det = {}


def _detectors():
    if not _det:
        d = cv2.data.haarcascades
        _det["face"] = cv2.CascadeClassifier(d + "haarcascade_frontalface_default.xml")
        _det["eye"] = cv2.CascadeClassifier(d + "haarcascade_eye_tree_eyeglasses.xml")
    return _det["face"], _det["eye"]


def _lap(g):
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def _shot_time(ex):
    t = ex.get_ifd(0x8769).get(36867) or ex.get(306)
    try:
        return datetime.strptime(str(t).strip(), "%Y:%m:%d %H:%M:%S").timestamp()
    except Exception:
        return None


def analyze(path, work=1600):
    """Đo các chỉ số của 1 ảnh. Đọc JPEG ở độ phân giải giảm để chạy nhanh."""
    r = {"file": os.path.basename(path), "path": path}
    try:
        im = Image.open(path)
        ex = im.getexif()
        r["time"] = _shot_time(ex)
        r["iso"] = ex.get_ifd(0x8769).get(34855)
        im.draft("RGB", (work, work))
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((work, work))
        rgb = np.asarray(im)
        g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        H, W = g.shape
        face_c, eye_c = _detectors()

        faces = face_c.detectMultiScale(g, 1.1, 6, minSize=(max(36, W // 45),) * 2)
        faces = sorted(faces, key=lambda f: f[2] * f[3], reverse=True)[:4]
        r["nfaces"] = len(faces)

        # Độ nét: ưu tiên vùng mặt, không có mặt thì lấy vùng nét nhất (chủ thể)
        tiles = [_lap(g[y:y + H // 4, x:x + W // 4])
                 for y in range(0, H - H // 4 + 1, H // 4) for x in range(0, W - W // 4 + 1, W // 4)]
        tile_sharp = float(np.percentile(tiles, 90))
        face_sharp, closed, checked, cut = 0.0, 0, 0, False
        for i, (x, y, w, h) in enumerate(faces):
            roi = g[y:y + h, x:x + w]
            face_sharp = max(face_sharp, _lap(cv2.resize(roi, (160, 160), interpolation=cv2.INTER_AREA)))
            if w >= 120:  # chỉ xét mắt khi mặt đủ lớn
                checked += 1
                eyes = eye_c.detectMultiScale(roi[: int(h * 0.6)], 1.1, 4, minSize=(w // 9,) * 2)
                if len(eyes) == 0:
                    closed += 1
            if i == 0 and (y < H * 0.01 or x <= 1 or x + w >= W - 1):
                cut = True
        r["sharp"] = round(max(face_sharp, tile_sharp), 1)
        r["eyes_closed"] = checked > 0 and closed / checked >= 0.5
        r["head_cut"] = cut

        # Ánh sáng & màu
        r["L"] = round(float(g.mean()), 1)
        r["hi"] = round(float((g >= 250).mean()), 4)
        small = cv2.resize(rgb, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        lab = cv2.cvtColor(small, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
        r["cast"] = round(float(math.hypot(lab[:, 1].mean() - 128, lab[:, 2].mean() - 128)), 1)

        # Dữ liệu cho bước chỉnh: mặt (chuẩn hóa), thống kê màu, góc nghiêng
        r["W"], r["H"] = W, H
        r["faces"] = [[round(x / W, 4), round(y / H, 4), round(w / W, 4), round(h / H, 4)] for x, y, w, h in faces]
        r["st"] = stats(rgb, r["faces"])
        r["angle"] = tilt(g)

        # dHash để dò ảnh trùng khung hình
        d = cv2.resize(g, (9, 8), interpolation=cv2.INTER_AREA)
        r["hash"] = int("".join("1" if b else "0" for b in (d[:, 1:] > d[:, :-1]).flatten()), 2)
    except Exception as e:
        r["err"] = str(e)
    return r


def _score(rows, cfg):
    ok = [r for r in rows if "err" not in r]
    if not ok:
        return
    sh = np.array([r["sharp"] for r in ok])
    pct = sh.argsort().argsort() / max(len(ok) - 1, 1)
    for r, p in zip(ok, pct):
        bad, fix = [], []
        if r["sharp"] < cfg["blur_abs"] or (p < cfg["blur_pct"] and r["sharp"] < 2 * cfg["blur_abs"]):
            bad.append("mờ/out nét")
        if r["eyes_closed"]:  # bộ dò mắt Haar chưa tin cậy -> chỉ trừ điểm
            fix.append("nghi nhắm mắt")
        if r["head_cut"]:
            bad.append("cắt mặt/đầu")
        if r["L"] < cfg["too_dark"] or r["L"] > cfg["too_bright"]:
            bad.append("sáng/tối quá mức")
        elif r["L"] < cfg["dark"]:
            fix.append("thiếu sáng")
        elif r["L"] > cfg["bright"] or r["hi"] > cfg["clip_hi"]:
            fix.append("cháy sáng")
        if r["cast"] > cfg["cast"]:
            fix.append("ám màu")
        r["bad"], r["fix"] = bad, fix
        r["score"] = round(60 * float(p) + 10 * (r["nfaces"] > 0)
                           - 10 * abs(r["L"] - 125) / 125 - 6 * len(fix) - 35 * len(bad), 1)


def select(rows, cfg):
    """Chấm điểm, gom ảnh trùng, giữ tối thiểu min_keep_ratio."""
    _score(rows, cfg)
    ok = sorted((r for r in rows if "err" not in r), key=lambda r: (r["time"] or 0, r["file"]))
    # Gom ảnh chụp liên tiếp cùng khung hình
    groups, cur = [], []
    for r in ok:
        if cur:
            p = cur[-1]
            near = r["time"] is None or p["time"] is None or abs(r["time"] - p["time"]) <= cfg["dup_seconds"]
            if near and bin(r["hash"] ^ p["hash"]).count("1") <= cfg["dup_hamming"]:
                cur.append(r)
                continue
            groups.append(cur)
        cur = [r]
    if cur:
        groups.append(cur)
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
        else:
            r["status"], r["reason"] = "GIỮ", ", ".join("cần chỉnh " + f for f in r["fix"])

    need = math.ceil(cfg["min_keep_ratio"] * len(rows)) - sum(r["status"] == "GIỮ" for r in rows)
    if need > 0:  # cứu thêm ảnh điểm cao nhất để đủ tỉ lệ tối thiểu
        for r in sorted((r for r in ok if r["status"] == "LOẠI"), key=lambda r: -r["score"])[:need]:
            r["status"], r["reason"] = "GIỮ (cứu)", r["reason"] + " -> bổ sung đủ tỉ lệ"
    return rows


def safe_name(s):
    return re.sub(r'[<>:"/\\|?*]+', "-", s).strip(" .") or "Su kien"


def run(inp, out_root, event, date_str, progress=None, cfg=None, log=print):
    """Chạy Bước 1 (lọc) + Bước 2 (chỉnh, xuất). date_str dạng dd-mm-yyyy. Trả về (thư mục xuất, file báo cáo, thống kê)."""
    cfg = cfg or load_config()
    progress = progress or (lambda i, n, msg: None)
    files = sorted(os.path.join(inp, f) for f in os.listdir(inp) if f.lower().endswith(EXTS))
    n = len(files)
    if not n:
        raise ValueError("Không tìm thấy ảnh JPG trong thư mục đầu vào.")

    rows = []
    workers = max(1, (os.cpu_count() or 2) - 1)
    with ProcessPoolExecutor(workers) as ex:
        for i, r in enumerate(ex.map(analyze, files, [cfg["work_size"]] * n, chunksize=2), 1):
            rows.append(r)
            progress(i, n, "Phân tích " + r["file"])
    select(rows, cfg)

    folder = f"{date_str}_{safe_name(event)}"
    dest = os.path.join(out_root, folder)
    os.makedirs(dest, exist_ok=True)
    kept = [r for r in rows if r["status"].startswith("GIỮ")]
    from .edit import edit_all
    edit_all(kept, dest, cfg, progress, log)

    rep_dir = os.path.join(ROOT, "reports")
    os.makedirs(rep_dir, exist_ok=True)
    rep = os.path.join(rep_dir, folder + ".csv")
    cols = ["file", "status", "reason", "score", "sharp", "nfaces", "eyes_closed", "head_cut", "L", "hi", "cast", "ratio", "angle_fix", "out_kb", "acr"]
    with open(rep, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["file"]))
    stats = {"total": n, "kept": len(kept), "rescued": sum(r["status"] == "GIỮ (cứu)" for r in rows)}
    return dest, rep, stats


if __name__ == "__main__":  # python -m phototk.filter IN OUT "Tên" [dd-mm-yyyy]
    import sys
    a = sys.argv[1:]
    d = a[3] if len(a) > 3 else datetime.now().strftime("%d-%m-%Y")
    print(run(a[0], a[1], a[2], d, lambda i, n, m: print(f"\r{i}/{n}", end="")))
