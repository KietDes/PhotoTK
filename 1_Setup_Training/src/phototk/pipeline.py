"""Điều phối một lần chạy: tìm ảnh -> (phân tích) -> (lọc) -> chỉnh/xuất theo module đã chọn -> báo cáo.
Mỗi việc là một module độc lập, bật/tắt bằng OPTIONS (giao diện chỉ là các ô tích)."""
import os, csv, math, time, threading
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime

from . import ROOT, load_config, options
from .filter import EXTS, Stopped, analyze, select, safe_name


class Control:
    """Tạm dừng / tiếp tục / hủy một lần chạy (an toàn giữa các luồng)."""

    def __init__(self):
        self._stop, self._pause = threading.Event(), threading.Event()

    def stop(self):
        self._stop.set()

    def pause(self):
        self._pause.set()

    def resume(self):
        self._pause.clear()

    @property
    def stopped(self):
        return self._stop.is_set()

    @property
    def paused(self):
        return self._pause.is_set()

    def wait(self):
        """Gọi giữa các ảnh: đứng chờ khi đang tạm dừng. Trả True nếu đã bấm Hủy."""
        while self._pause.is_set() and not self._stop.is_set():
            time.sleep(0.2)
        return self._stop.is_set()


def find_images(inp, limit, log):
    """Danh sách ảnh trong thư mục (không đọc thư mục con), tối đa `limit` ảnh mỗi lần chạy."""
    names = sorted(f for f in os.listdir(inp) if os.path.isfile(os.path.join(inp, f)))
    imgs = [f for f in names if f.lower().endswith(EXTS)]
    if not imgs:
        raise ValueError("Không tìm thấy ảnh (JPG/PNG/TIFF/WebP) trong thư mục ảnh gốc.")
    kinds = Counter(os.path.splitext(f)[1].lower().lstrip(".").replace("jpeg", "jpg").replace("tiff", "tif").upper()
                    for f in imgs)
    msg = f"Tìm thấy {len(imgs)} ảnh (" + ", ".join(f"{v} {k}" for k, v in kinds.most_common()) + ")"
    skip = [f for f in names if not f.lower().endswith(EXTS) and not f.lower().endswith((".ini", ".db"))]
    if skip:
        msg += f"; bỏ qua {len(skip)} file không phải ảnh: {', '.join(skip[:5])}{'…' if len(skip) > 5 else ''}"
    sub = sum(os.path.isdir(os.path.join(inp, f)) for f in os.listdir(inp))
    if sub:
        msg += f"; có {sub} thư mục con KHÔNG được đọc"
    log(msg + ".")
    if len(imgs) > limit:
        log(f"⚠ Mỗi lần chạy tối đa {limit} ảnh: làm {limit} ảnh đầu (đến {imgs[limit - 1]}); "
            f"còn {len(imgs) - limit} ảnh từ {imgs[limit]} trở đi — chuyển sang thư mục khác rồi chạy lần nữa.")
        imgs = imgs[:limit]
    return [os.path.join(inp, f) for f in imgs]


def run(inp, out_root, event, date_str, opt=None, progress=None, log=print, ctl=None, cfg=None, tuner=None):
    """Chạy toàn bộ. date_str dạng dd-mm-yyyy. opt: xem phototk.options().
    Trả về (thư mục xuất, file báo cáo, thống kê). Người dùng Hủy lúc đang phân tích -> ném Stopped."""
    cfg = dict(cfg or load_config())
    opt = options(**(opt or {}))
    from .styles import get
    cfg["style"] = opt["style"] or cfg.get("style")
    cfg.update(get(cfg["style"])["filter"])     # ngưỡng lọc riêng theo kiểu (vd. buổi tối nới mờ/tối)
    progress = progress or (lambda i, n, msg: None)
    ctl = ctl or Control()
    t_start = time.time()

    folder = f"{date_str}_{safe_name(event)}"
    dest = os.path.join(out_root, folder)
    if os.path.normcase(os.path.abspath(dest)) == os.path.normcase(os.path.abspath(inp)):
        raise ValueError("Thư mục xuất trùng với thư mục ảnh gốc — hãy chọn nơi khác để không ghi đè ảnh gốc.")
    files = find_images(inp, int(cfg["max_files"]), log)
    n = len(files)

    need_analysis = opt["filter"] or opt["color"] or opt["crop"]
    if need_analysis:
        log(f"BƯỚC 1/3 — Phân tích {n} ảnh (độ nét, khuôn mặt, nhắm mắt, ánh sáng, màu, bố cục)…")
        rows = []
        workers = max(1, min((os.cpu_count() or 2) - 1, 8))
        with ProcessPoolExecutor(workers) as ex:
            for i, r in enumerate(ex.map(analyze, files, [cfg["work_size"]] * n, chunksize=2), 1):
                rows.append(r)
                progress(i, n, "Phân tích " + r["file"])
                if "err" in r:
                    log(f"[{i}/{n}] ✖ {r['file']}: không đọc được ({r['err'].splitlines()[0][:120]})")
                else:
                    log(f"[{i}/{n}] {r['file']}: {r['nclear']} mặt rõ, sáng {r['L']:.0f}"
                        + (", nghiêng %+.1f°" % r["angle"] if r["angle"] else ""))
                if ctl.wait():
                    ex.shutdown(wait=False, cancel_futures=True)
                    raise Stopped("Đã hủy khi đang phân tích ảnh (chưa xuất ảnh nào).")
    else:
        log("BƯỚC 1/3 — Bỏ qua phân tích (không lọc, không chỉnh màu, không crop).")
        rows = [{"file": os.path.basename(p), "path": p} for p in files]

    if opt["filter"]:
        if opt["keep_unit"] == "%":
            target = max(1, math.ceil(n * float(opt["keep"]) / 100))
            log(f"BƯỚC 2/3 — Lọc: giữ {opt['keep']:g}% = {target}/{n} ảnh đẹp nhất…")
        else:
            target = max(1, int(opt["keep"]))
            log(f"BƯỚC 2/3 — Lọc: giữ {min(target, n)}/{n} ảnh đẹp nhất…")
        select(rows, cfg, target)
        why = Counter()
        for r in rows:
            if not r["status"].startswith("GIỮ"):
                why[r["reason"].split(",")[0].split(" -> ")[0].split(", giữ")[0][:40]] += 1
                log(f"  LOẠI {r['file']}: {r['reason']}")
        if why:
            log("  Lý do loại: " + "; ".join(f"{k} ({v})" for k, v in why.most_common(8)))
    else:
        log("BƯỚC 2/3 — Không lọc: làm tất cả ảnh.")
        for r in rows:
            r["status"], r["reason"] = ("LOẠI", "lỗi đọc file: " + r["err"]) if "err" in r else ("GIỮ", "không lọc")
    kept = [r for r in rows if r["status"].startswith("GIỮ")]
    log(f"Giữ {len(kept)}/{n} ảnh.")

    os.makedirs(dest, exist_ok=True)
    log(f"BƯỚC 3/3 — Chỉnh và xuất {len(kept)} ảnh vào: {dest}")
    from .edit import edit_all
    done = edit_all(kept, dest, cfg, opt, progress, log, ctl.wait, tuner)

    rep = write_report(rows, folder, cfg)
    stats = {"total": n, "kept": len(kept), "rescued": sum(r["status"] == "GIỮ (cứu)" for r in rows),
             "done": done, "stopped": ctl.stopped, "seconds": round(time.time() - t_start),
             "files": [r["out_name"] for r in kept if r.get("out_name")]}
    return dest, rep, stats


def write_report(rows, folder, cfg):
    """Báo cáo CSV từng ảnh (giữ/loại, lý do, thông số, các bước đã làm). Chỉ giữ vài báo cáo gần nhất."""
    rep_dir = os.path.join(ROOT, "reports")
    os.makedirs(rep_dir, exist_ok=True)
    rep = os.path.join(rep_dir, folder + ".csv")
    old = sorted((os.path.join(rep_dir, f) for f in os.listdir(rep_dir) if f.endswith(".csv")), key=os.path.getmtime)
    for f in old[:max(0, len(old) - cfg["keep_reports"] + 1)]:
        try:
            os.remove(f)
        except OSError:
            pass
    cols = ["file", "status", "reason", "out_name", "out_px", "out_kb", "steps", "ratio", "comp", "angle_fix", "score", "sharp_rel",
            "obstruct", "nclear", "nfaces", "blink_main", "closed_ratio", "smile", "head_cut", "L", "hi", "cast", "bal", "acr", "adj"]
    try:
        f = open(rep, "w", newline="", encoding="utf-8-sig")
    except PermissionError:      # báo cáo cũ cùng tên đang mở trong Excel
        rep = os.path.join(rep_dir, f"{folder}_{datetime.now():%H%M%S}.csv")
        f = open(rep, "w", newline="", encoding="utf-8-sig")
    with f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["file"]))
    return rep


if __name__ == "__main__":  # python -m phototk.pipeline IN OUT "Tên" [dd-mm-yyyy] [khóa=giá trị ...]
    import sys, json
    a = [x for x in sys.argv[1:] if "=" not in x]
    kv = dict(x.split("=", 1) for x in sys.argv[1:] if "=" in x)
    o = {k: json.loads(v) if v[:1] in "0123456789tf[{\"" else v for k, v in kv.items()}
    d = a[3] if len(a) > 3 else datetime.now().strftime("%d-%m-%Y")
    res = run(a[0], a[1], a[2], d, o)
    print(res[0], res[1], {k: v for k, v in res[2].items() if k != "files"})
