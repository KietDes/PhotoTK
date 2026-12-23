"""Đo kết quả sau chỉnh (dev): sáng mặt, sáng trung vị, màu da, điểm trắng -> xem các ảnh có ĐỀU nhau không.
   python tools/measure.py THU_MUC_ANH [contact.jpg THU_MUC_GOC]"""
import os, sys
import numpy as np, cv2
from PIL import Image, ImageOps, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from phototk.tune import stats
from phototk.faces import detect

EXT = (".jpg", ".jpeg", ".png")


def small(p, n=1400):
    im = Image.open(p)
    im.draft("RGB", (n, n))
    im = ImageOps.exif_transpose(im).convert("RGB")
    full = im.size
    im.thumbnail((n, n))
    return im, full


def main(d, sheet=None, src=None):
    rows = []
    for f in sorted(os.listdir(d)):
        if not f.lower().endswith(EXT):
            continue
        im, full = small(os.path.join(d, f))
        rgb = np.asarray(im)
        H, W = rgb.shape[:2]
        fs = [[x / W, y / H, w / W, h / H] for x, y, w, h, _ in detect(rgb)]
        st = stats(rgb, fs)
        rows.append((f, full, st, os.path.getsize(os.path.join(d, f)) // 1024))
        print(f"{f:16s} {full[0]}x{full[1]} {rows[-1][3]:6d}KB Lface={st.get('Lface', float('nan')):5.1f} Lmed={st['Lmed']:5.1f} "
              f"p5={st['Lp5']:4.1f} p95={st['Lp95']:5.1f} clip={st['clip']:.3f} skin=({st.get('skin_a', 0):4.1f},{st.get('skin_b', 0):4.1f}) "
              f"white=({st['a']:4.1f},{st['b']:4.1f}) wf={st['white_frac']:.2f}")
    lf = [r[2]["Lface"] for r in rows if "Lface" in r[2]]
    if lf:
        print(f"== Lface: tb {np.mean(lf):.1f}, lệch chuẩn {np.std(lf):.1f}, min {min(lf):.1f}, max {max(lf):.1f} ({len(lf)} ảnh có mặt)")
    if sheet:
        tw, th, pad = 300, 300, 4
        cols = 4 if src else 6
        cells = []
        for f, *_ in rows:
            pair = []
            if src:
                cand = [x for x in os.listdir(src) if os.path.splitext(x)[0].lower() == os.path.splitext(f)[0].lower()]
                if cand:
                    pair.append(small(os.path.join(src, cand[0]), tw)[0])
            pair.append(small(os.path.join(d, f), tw)[0])
            cell = Image.new("RGB", ((tw + pad) * len(pair), th + 16), "white")
            for i, im in enumerate(pair):
                im.thumbnail((tw, th))
                cell.paste(im, (i * (tw + pad) + (tw - im.width) // 2, 16 + (th - im.height) // 2))
            ImageDraw.Draw(cell).text((2, 2), f, fill="black")
            cells.append(cell)
        cw, ch = cells[0].size
        n = (2 if src else cols)
        out = Image.new("RGB", (cw * n + pad, ch * ((len(cells) + n - 1) // n)), "white")
        for i, c in enumerate(cells):
            out.paste(c, ((i % n) * cw, (i // n) * ch))
        out.save(sheet, quality=85)


if __name__ == "__main__":
    main(*sys.argv[1:4])
