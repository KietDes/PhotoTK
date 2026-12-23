"""Cửa sổ CHỈNH MẪU: chủ dự án kéo thanh chỉnh trên 5 ảnh khó nhất của lô, app áp cho các ảnh còn lại.
Ảnh xem trước đã qua đúng các bước tự động (crop, Photoshop, cân bằng) nên thấy sao xuất ra vậy."""
import tkinter as tk
from tkinter import ttk, messagebox

import cv2
import numpy as np
from PIL import Image, ImageTk

from .look import SLIDERS, NEUTRAL, adjust

NAVY, SKY, YEL, INK, BG, CARD, MUTE = "#003B8E", "#0A84FF", "#FFC928", "#0D0D0D", "#F2F4F7", "#FFFFFF", "#5B6575"
FONT = "Segoe UI"


def render(case, adj):
    """Ảnh xem trước của một ảnh mẫu với bộ thông số adj — cùng công thức với lúc xuất thật."""
    m = float(adj.get("look", 100)) / 100
    pre, full = case["pre"], case["full"]
    if abs(m - 1) < 0.005:
        rgb = full
    else:
        rgb = np.clip(pre.astype(np.float32) + m * (full.astype(np.float32) - pre), 0, 255).astype(np.uint8)
    rgb = adjust(rgb, adj)
    if case.get("film"):
        from .edit import film
        rgb = film(rgb, case["film"], 0)
    return rgb


class TuneWindow(tk.Toplevel):
    """done(result): result = danh sách thông số (mỗi ảnh mẫu một dict) hoặc None nếu bỏ qua."""

    def __init__(self, master, cases, done):
        super().__init__(master)
        self.title("Chỉnh mẫu — kéo thanh chỉnh, app sẽ áp cho cả lô")
        self.configure(bg=BG)
        self.done, self.closed = done, False
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        mw, mh = max(420, min(sw - 470, 1100)), max(360, sh - 190)
        self.cases = []
        for c in cases:                                   # thu ảnh vừa khung xem một lần, kéo thanh sẽ mượt
            h, w = c["pre"].shape[:2]
            k = min(mw / w, mh / h, 1.0)
            if k < 1:
                size = (max(1, round(w * k)), max(1, round(h * k)))
                c = {**c, "pre": cv2.resize(c["pre"], size, interpolation=cv2.INTER_AREA),
                     "full": cv2.resize(c["full"], size, interpolation=cv2.INTER_AREA)}
            self.cases.append(c)
        self.adj = [dict(NEUTRAL) for _ in self.cases]
        self.i, self._job, self._hold = 0, None, False

        left = tk.Frame(self, bg="#1B1F27", width=mw, height=mh)
        left.pack(side="left", fill="both", expand=True, padx=(12, 0), pady=12)
        left.pack_propagate(False)
        self.pic = tk.Label(left, bg="#1B1F27")
        self.pic.pack(expand=True)

        right = tk.Frame(self, bg=CARD, padx=16, pady=12)
        right.pack(side="left", fill="y", padx=12, pady=12)
        self.head = tk.Label(right, bg=CARD, fg=NAVY, font=(FONT, 12, "bold"), anchor="w", justify="left")
        self.head.pack(fill="x")
        self.why = tk.Label(right, bg=CARD, fg=MUTE, font=(FONT, 9), anchor="w", justify="left", wraplength=360)
        self.why.pack(fill="x", pady=(2, 8))
        self.vars, self.vals = {}, {}
        for key, label, lo, hi, dflt in SLIDERS:
            row = tk.Frame(right, bg=CARD)
            row.pack(fill="x", pady=(5, 0))
            tk.Label(row, text=label, bg=CARD, fg=INK, font=(FONT, 10, "bold")).pack(side="left")
            self.vals[key] = tk.Label(row, text="0", bg=CARD, fg=SKY, font=(FONT, 10, "bold"), width=5, anchor="e")
            self.vals[key].pack(side="right")
            v = tk.DoubleVar(value=dflt)
            s = ttk.Scale(right, from_=lo, to=hi, variable=v, length=360, command=lambda _v, k=key: self._moved(k))
            s.pack(fill="x")
            s.bind("<Double-Button-1>", lambda e, k=key, d=dflt: self._set(k, d))
            self.vars[key] = v
        tk.Label(right, text="Nhấp đúp vào một thanh để đưa thanh đó về mặc định.", bg=CARD, fg=MUTE,
                 font=(FONT, 9)).pack(anchor="w", pady=(6, 8))

        r = tk.Frame(right, bg=CARD)
        r.pack(fill="x")
        hold = ttk.Button(r, text="Giữ chuột: xem bản app tự chỉnh")
        hold.pack(side="left", fill="x", expand=True)
        hold.bind("<ButtonPress-1>", lambda e: self._compare(True))
        hold.bind("<ButtonRelease-1>", lambda e: self._compare(False))
        ttk.Button(r, text="Đặt lại ảnh này", command=self._reset).pack(side="left", padx=(6, 0))
        r = tk.Frame(right, bg=CARD)
        r.pack(fill="x", pady=(8, 0))
        self.prev_btn = ttk.Button(r, text="◀ Ảnh trước", command=lambda: self._go(-1))
        self.prev_btn.pack(side="left", fill="x", expand=True)
        self.next_btn = ttk.Button(r, text="Ảnh sau ▶", command=lambda: self._go(1))
        self.next_btn.pack(side="left", fill="x", expand=True, padx=(6, 0))
        ttk.Button(right, text="Dùng thông số ảnh này cho các ảnh mẫu còn lại", command=self._copy
                   ).pack(fill="x", pady=(8, 0))
        tk.Button(right, text="✔  ÁP DỤNG CHO CẢ LÔ", bg=YEL, fg=INK, activebackground="#FFA800", relief="flat",
                  font=(FONT, 12, "bold"), pady=8, command=self._apply).pack(fill="x", pady=(14, 0))
        ttk.Button(right, text="Bỏ qua — để app tự chỉnh hết", command=self._skip).pack(fill="x", pady=(6, 0))

        self.protocol("WM_DELETE_WINDOW", self._skip)
        self.bind("<Left>", lambda e: self._go(-1))
        self.bind("<Right>", lambda e: self._go(1))
        self._load()
        self.update_idletasks()
        w, h = min(self.winfo_reqwidth(), sw - 20), min(self.winfo_reqheight(), sh - 70)
        self.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 2 - 20)}")
        self.transient(master)
        self.lift()
        self.focus_force()
        self.grab_set()

    # ---- trạng thái
    def _load(self):
        c = self.cases[self.i]
        self.head.configure(text=f"Ảnh mẫu {self.i + 1}/{len(self.cases)} — {c['file']}")
        self.why.configure(text="Vì sao chọn: " + c["why"] + ". Bản đang thấy là bản app đã tự cân bằng; "
                                "bạn kéo cho tới khi vừa mắt.")
        for k, v in self.adj[self.i].items():
            self.vars[k].set(v)
            self.vals[k].configure(text=f"{v:+.0f}" if k != "look" else f"{v:.0f}")
        self.prev_btn.configure(state="normal" if self.i > 0 else "disabled")
        self.next_btn.configure(state="normal" if self.i < len(self.cases) - 1 else "disabled")
        self._draw()

    def _moved(self, key):
        v = round(self.vars[key].get())
        self.adj[self.i][key] = float(v)
        self.vals[key].configure(text=f"{v:+.0f}" if key != "look" else f"{v:.0f}")
        if self._job is None:                              # gộp các lần kéo liên tiếp: vẽ lại tối đa ~30 lần/giây
            self._job = self.after(30, self._draw)

    def _set(self, key, value):
        self.vars[key].set(value)
        self._moved(key)
        return "break"

    def _reset(self):
        self.adj[self.i] = dict(NEUTRAL)
        self._load()

    def _copy(self):
        for j in range(len(self.adj)):
            if j != self.i:
                self.adj[j] = dict(self.adj[self.i])
        messagebox.showinfo(self.title(), "Đã chép thông số của ảnh này sang các ảnh mẫu còn lại.\n"
                                          "Bấm 'Ảnh sau' để xem và chỉnh thêm từng ảnh.", parent=self)

    def _go(self, d):
        j = self.i + d
        if 0 <= j < len(self.cases):
            self.i = j
            self._load()

    def _compare(self, on):
        self._hold = on
        self._draw()

    def _draw(self):
        self._job = None
        if self.closed:
            return
        rgb = render(self.cases[self.i], NEUTRAL if self._hold else self.adj[self.i])
        self._img = ImageTk.PhotoImage(Image.fromarray(rgb))
        self.pic.configure(image=self._img)

    # ---- kết thúc
    def _finish(self, result):
        if self.closed:
            return
        self.closed = True
        self.grab_release()
        self.destroy()
        self.done(result)

    def _apply(self):
        self._finish([dict(a) for a in self.adj])

    def _skip(self):
        if messagebox.askyesno(self.title(), "Bỏ qua chỉnh mẫu?\nApp sẽ tự chỉnh toàn bộ lô ảnh.", parent=self):
            self._finish(None)
