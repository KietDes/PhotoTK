"""Giao diện PhotoTK theo bộ nhận diện TKUP (tkinter, không cần cài thêm)."""
import os, json, queue, threading, traceback
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from . import APP_NAME, VERSION, ROOT, load_config, OPTIONS, SIZES, options
from .filter import Stopped
from .pipeline import run, Control

FB_FILE = os.path.join(ROOT, "feedback", "feedback.json")
SETTINGS = os.path.join(ROOT, "settings.json")
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

# Màu TKUP
NAVY, SKY, SKY2, YEL, YEL2, INK, BG, CARD, MUTE, LIGHT = (
    "#003B8E", "#0A84FF", "#1D6FE7", "#FFC928", "#FFA800", "#0D0D0D", "#F2F4F7", "#FFFFFF", "#5B6575", "#DBEDFF")
FONT = "Segoe UI"


def _load(p, default):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _save(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.configure(bg=BG)
        self.q = queue.Queue()
        self.ctl = None                      # lần chạy hiện tại (None = đang rảnh)
        self.newver, self._asked = None, None
        st = _load(SETTINGS, {})
        self.cfg = load_config()
        self.v = {k: tk.StringVar(value=st.get(k, "")) for k in ("inp", "out", "event", "mail")}
        # Nơi xuất: "local" = trên máy (offline), "drive" = trong Google Drive (để lấy link gửi đi). Mỗi nơi nhớ một thư mục riêng.
        from .gdrive import drive_parts, drive_root
        old_out = st.get("out", "")
        self.place = tk.StringVar(value=st.get("place") or ("drive" if old_out and drive_parts(old_out) else "local"))
        self.outs = {"local": st.get("out_local", "" if drive_parts(old_out or "x") else old_out),
                     "drive": st.get("out_drive", old_out if old_out and drive_parts(old_out) else "")}
        if not self.outs["drive"] and drive_root():
            self.outs["drive"] = os.path.join(drive_root(), "PhotoTK_Xuat")
        if not self.outs["local"]:
            self.outs["local"] = os.path.join(os.path.expanduser("~"), "Pictures", "PhotoTK_Xuat")
        self.v["out"].set(self.outs[self.place.get()])
        self.v["date"] = tk.StringVar(value=datetime.now().strftime("%d-%m-%Y"))
        self.send = tk.BooleanVar(value=st.get("send", True))
        # Các module (ô tích). Cài đặt của bản 1.x (mode) được đổi sang ô tích tương ứng.
        o = dict(OPTIONS)
        old = st.get("mode")
        if old and "opt" not in st:
            o.update({"filter": old in ("filter", "target"), "color": old != "retouch", "crop": old != "retouch"})
            if old == "target" and str(st.get("target", "")).isdigit():
                o.update(keep=int(st["target"]), keep_unit="ảnh")
        o.update({k: v for k, v in st.get("opt", {}).items() if k in OPTIONS})
        self.o = {k: tk.BooleanVar(value=bool(o[k])) for k in ("filter", "color", "crop", "retouch", "sample")}
        self.keep = tk.StringVar(value=f"{float(o['keep']):g}" if str(o["keep"]).replace(".", "", 1).isdigit() else "30")
        self.keep_unit = tk.StringVar(value=o["keep_unit"] if o["keep_unit"] in ("%", "ảnh") else "%")
        self.fmt = tk.StringVar(value=o["fmt"] if o["fmt"] in ("jpg", "png") else "jpg")
        self.size_lbl = tk.StringVar(value=dict(SIZES).get(o["size"], SIZES[0][1]))
        from .styles import labels, DEFAULT
        self.styles = labels()
        cur = dict(self.styles).get(o.get("style") or st.get("style", DEFAULT), dict(self.styles)[DEFAULT])
        self.style_lbl = tk.StringVar(value=cur)
        self._style()
        self._header()
        nb = ttk.Notebook(self, style="T.TNotebook")
        nb.pack(fill="both", expand=True, padx=14, pady=(8, 12))
        self._tab_run(nb)
        self._tab_google(nb)
        self._tab_feedback(nb)
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.after(100, self._poll)

    # ---------- giao diện chung ----------
    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", font=(FONT, 10), background=BG)
        s.configure("T.TNotebook", background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0))
        s.configure("T.TNotebook.Tab", font=(FONT, 10, "bold"), padding=(18, 7), background=LIGHT,
                    foreground=NAVY, borderwidth=0)
        s.map("T.TNotebook.Tab", background=[("selected", NAVY)], foreground=[("selected", "white")])
        s.configure("Card.TFrame", background=CARD)
        s.configure("Bg.TFrame", background=BG)
        s.configure("L.TLabel", background=CARD, foreground=INK, font=(FONT, 10, "bold"))
        s.configure("M.TLabel", background=CARD, foreground=MUTE, font=(FONT, 9))
        s.configure("H.TLabel", background=CARD, foreground=NAVY, font=(FONT, 11, "bold"))
        s.configure("TEntry", fieldbackground="#FAFBFD", bordercolor="#C9D3E1", lightcolor=SKY, padding=5)
        s.configure("Pick.TButton", font=(FONT, 9, "bold"), background=SKY, foreground="white", borderwidth=0, padding=(10, 5))
        s.map("Pick.TButton", background=[("active", SKY2)])
        s.configure("Run.TButton", font=(FONT, 13, "bold"), background=YEL, foreground=INK, borderwidth=0, padding=(10, 10))
        s.map("Run.TButton", background=[("active", YEL2), ("disabled", "#E5E7EB")], foreground=[("disabled", "#9CA3AF")])
        s.configure("Pause.TButton", font=(FONT, 11, "bold"), background=SKY, foreground="white", borderwidth=0, padding=(10, 10))
        s.map("Pause.TButton", background=[("active", SKY2), ("disabled", "#E5E7EB")], foreground=[("disabled", "#9CA3AF")])
        s.configure("Stop.TButton", font=(FONT, 11, "bold"), background="#DC2626", foreground="white", borderwidth=0,
                    padding=(10, 10))
        s.map("Stop.TButton", background=[("active", "#B91C1C"), ("disabled", "#E5E7EB")],
              foreground=[("disabled", "#9CA3AF")])
        s.configure("Sky.Horizontal.TProgressbar", troughcolor=LIGHT, background=SKY, bordercolor=LIGHT,
                    lightcolor=SKY, darkcolor=SKY, thickness=14)
        s.configure("C.TCheckbutton", background=CARD, foreground=INK, font=(FONT, 10, "bold"))
        s.map("C.TCheckbutton", background=[("active", CARD)])
        s.configure("S.TCheckbutton", background=CARD, foreground=INK, font=(FONT, 9))
        s.map("S.TCheckbutton", background=[("active", CARD)], foreground=[("disabled", "#9CA3AF")])
        s.map("C.TCheckbutton", foreground=[("disabled", "#9CA3AF")])
        s.configure("C.TRadiobutton", background=CARD, foreground=INK)
        s.map("C.TRadiobutton", background=[("active", CARD)])

    def _header(self):
        logo_bg = "#02317A"
        self._logo = None
        try:
            from PIL import Image, ImageTk
            im = Image.open(os.path.join(ASSETS, "logo_dark.png")).convert("RGB")
            logo_bg = "#%02x%02x%02x" % im.getpixel((2, 2))
            im.thumbnail((60, 60))
            self._logo = ImageTk.PhotoImage(im)
        except Exception:
            pass
        h = tk.Frame(self, bg=logo_bg)
        h.pack(fill="x")
        if self._logo:
            tk.Label(h, image=self._logo, bg=logo_bg).pack(side="left", padx=(16, 10), pady=4)
        t = tk.Frame(h, bg=logo_bg)
        t.pack(side="left", pady=6)
        tk.Label(t, text="PhotoTK", font=(FONT, 18, "bold"), fg="white", bg=logo_bg).pack(anchor="w")
        tk.Label(t, text="Lọc  •  Cân bằng màu  •  Crop  •  Retouch  •  Gửi ảnh tự động", font=(FONT, 9, "bold"),
                 fg=YEL, bg=logo_bg).pack(anchor="w")
        tk.Label(h, text=f"v{VERSION}", font=(FONT, 11, "bold"), fg=NAVY, bg=YEL, padx=10, pady=3
                 ).pack(side="right", padx=16)
        self.upd = tk.Button(h, font=(FONT, 10, "bold"), fg=INK, bg=YEL, activebackground=YEL2, relief="flat",
                             padx=12, pady=4, cursor="hand2", command=self._update)
        tk.Frame(self, bg=YEL, height=4).pack(fill="x")
        from .updater import installed
        if installed():
            self.after(1500, self._check_update)

    # ---------- cập nhật từ xa ----------
    def _check_update(self):
        """Hỏi GitHub xem có bản mới (lúc mở app và mỗi 30 phút). Có -> hiện nút + hỏi cập nhật ngay."""
        def go():
            from .updater import check
            r = check()
            if r:
                self.after(0, lambda: self._offer(r))
        threading.Thread(target=go, daemon=True).start()
        self.after(30 * 60 * 1000, self._check_update)

    def _offer(self, info):
        self.newver = info
        self.upd.configure(text=f"⬆  Cập nhật v{info['version']}", state="normal")
        self.upd.pack(side="right")
        if self.ctl is None and self._asked != info["version"]:   # đang chạy lô ảnh thì không làm phiền, chỉ hiện nút
            self._asked = info["version"]
            notes = str(info.get("notes", "")).strip()
            if messagebox.askyesno(APP_NAME, f"Đã có PhotoTK v{info['version']} (máy này đang dùng v{VERSION}).\n\n"
                                   + (notes + "\n\n" if notes else "")
                                   + "Cập nhật ngay? App tự tải, tự cài và mở lại (khoảng 10–30 giây)."):
                self._update()

    def _update(self):
        if self.ctl is not None:
            messagebox.showinfo(APP_NAME, "Đang chạy lô ảnh — chờ xong (hoặc Hủy) rồi bấm Cập nhật.")
            return
        info = self.newver
        self.upd.configure(text="Đang cập nhật…", state="disabled")
        self.btn.configure(state="disabled")

        def go():
            try:
                from .updater import apply
                ok = apply(info, lambda m: self.q.put(("log", m)))
            except Exception as e:
                ok = e
            self.after(0, lambda: self._updated(info, ok))
        threading.Thread(target=go, daemon=True).start()

    def _updated(self, info, ok):
        import sys, subprocess, webbrowser
        ver = info["version"]
        if ok == "ok":
            messagebox.showinfo(APP_NAME, f"Đã cập nhật lên v{ver}. PhotoTK sẽ mở lại.")
            subprocess.Popen([sys.executable, "-E", "-s", "-m", "phototk"], cwd=os.path.join(ROOT, "app"))
            self.destroy()
            return
        if ok == "setup":
            url = info.get("setup_url") or "https://github.com/KietDes/PhotoTK"
            if messagebox.askyesno(APP_NAME, f"Bản v{ver} cần bộ cài đầy đủ (thư viện mới).\n\nMở trang tải bộ cài? "
                                   "Tải PhotoTK_Setup về, giải nén, bấm 'Cai dat PhotoTK.bat' — cài đè, giữ nguyên cài đặt."):
                webbrowser.open(url)
        else:
            messagebox.showerror(APP_NAME, f"Không cập nhật được: {ok}\nBản đang dùng vẫn nguyên vẹn. Thử lại sau.")
        self.upd.configure(text=f"⬆  Cập nhật v{ver}", state="normal")
        self.btn.configure(state="normal")

    def _card(self, parent, title=None):
        outer = ttk.Frame(parent, style="Bg.TFrame")
        c = ttk.Frame(outer, style="Card.TFrame", padding=(14, 10))
        c.pack(fill="both", expand=True)
        if title:
            ttk.Label(c, text=title, style="H.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
        return outer, c

    # ---------- Tab chạy ----------
    def _tab_run(self, nb):
        f = ttk.Frame(nb, style="Bg.TFrame", padding=(0, 10, 0, 0))
        nb.add(f, text="  Chạy  ")
        left = ttk.Frame(f, style="Bg.TFrame")
        left.pack(side="left", fill="y")
        right = ttk.Frame(f, style="Bg.TFrame")
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))

        # 1. Ảnh & sự kiện
        outer, c = self._card(left, "1. Ảnh và sự kiện")
        outer.pack(fill="x")
        rows = [("Thư mục ảnh gốc", "inp", True, 1), ("Thư mục xuất", "out", True, 3),
                ("Tên sự kiện", "event", False, 5), ("Ngày (dd-mm-yyyy)", "date", False, 6)]
        for lbl, key, browse, i in rows:
            ttk.Label(c, text=lbl, style="L.TLabel").grid(row=i, column=0, sticky="w", pady=3, padx=(0, 10))
            ttk.Entry(c, textvariable=self.v[key], width=34).grid(row=i, column=1, sticky="we", pady=3)
            if browse:
                ttk.Button(c, text="Chọn…", style="Pick.TButton",
                           command=lambda k=key: self._pick(k)).grid(row=i, column=2, padx=(6, 0))
        ttk.Label(c, text="Xuất ra", style="L.TLabel").grid(row=2, column=0, sticky="w", pady=3, padx=(0, 10))
        rp = ttk.Frame(c, style="Card.TFrame")
        rp.grid(row=2, column=1, columnspan=2, sticky="w", pady=3)
        ttk.Radiobutton(rp, text="Trên máy (offline)", value="local", variable=self.place, style="C.TRadiobutton",
                        command=self._place_changed).pack(side="left")
        ttk.Radiobutton(rp, text="Google Drive (lấy link gửi đi)", value="drive", variable=self.place,
                        style="C.TRadiobutton", command=self._place_changed).pack(side="left", padx=(12, 0))
        self.place_hint = ttk.Label(c, text="", style="M.TLabel")
        self.place_hint.grid(row=4, column=1, columnspan=2, sticky="w")
        c.columnconfigure(1, weight=1)

        # 2. Việc cần làm: mỗi việc một ô tích, độc lập nhau
        outer, c = self._card(left, "2. Tích chọn việc cần làm")
        outer.pack(fill="x", pady=(10, 0))
        r1 = ttk.Frame(c, style="Card.TFrame")
        r1.grid(row=1, column=0, sticky="w", pady=2)
        ttk.Checkbutton(r1, text="Lọc ảnh đẹp — giữ lại", variable=self.o["filter"], style="C.TCheckbutton",
                        command=self._opt_changed).pack(side="left")
        self.keep_entry = ttk.Entry(r1, textvariable=self.keep, width=6, justify="center")
        self.keep_entry.pack(side="left", padx=(6, 4))
        self.keep_box = ttk.Combobox(r1, textvariable=self.keep_unit, values=["%", "ảnh"], state="readonly", width=4)
        self.keep_box.pack(side="left")
        ttk.Label(c, text="Bỏ ảnh mờ, nhắm mắt, cắt mặt, trùng khung; chọn ảnh điểm cao nhất.",
                  style="M.TLabel").grid(row=2, column=0, sticky="w", padx=(22, 0))
        r3 = ttk.Frame(c, style="Card.TFrame")
        r3.grid(row=3, column=0, sticky="w", pady=(8, 2))
        ttk.Checkbutton(r3, text="Cân bằng sáng + màu (Photoshop)", variable=self.o["color"], style="C.TCheckbutton",
                        command=self._opt_changed).pack(side="left")
        r4 = ttk.Frame(c, style="Card.TFrame")
        r4.grid(row=4, column=0, sticky="w", padx=(22, 0))
        ttk.Label(r4, text="Lớp màu:", style="M.TLabel").pack(side="left")
        self.style_box = ttk.Combobox(r4, textvariable=self.style_lbl, values=[l for _, l in self.styles],
                                      state="readonly", width=36)
        self.style_box.pack(side="left", padx=(6, 0))
        ttk.Label(c, text="Cân sáng + cân trắng trước, rồi mới đổ lớp màu — liều tự tăng giảm theo từng ảnh.",
                  style="M.TLabel").grid(row=5, column=0, sticky="w", padx=(22, 0))
        self.sample_box = ttk.Checkbutton(c, text="Làm mẫu trước: tôi tự kéo thanh chỉnh 5 ảnh khó nhất",
                                          variable=self.o["sample"], style="S.TCheckbutton")
        self.sample_box.grid(row=6, column=0, sticky="w", padx=(22, 0), pady=(2, 0))
        ttk.Checkbutton(c, text="Crop theo bố cục + xoay thẳng", variable=self.o["crop"], style="C.TCheckbutton"
                        ).grid(row=7, column=0, sticky="w", pady=(8, 2))
        ttk.Label(c, text="Bố cục 1/3, đối xứng, trung tâm, đường dẫn; đúng tỉ lệ, không kéo dãn, không cắt người.",
                  style="M.TLabel").grid(row=8, column=0, sticky="w", padx=(22, 0))
        ttk.Checkbutton(c, text="Retouch da (mụn, da, răng — giữ vân da)", variable=self.o["retouch"],
                        style="C.TCheckbutton").grid(row=9, column=0, sticky="w", pady=(8, 2))

        # 3. Xuất & gửi
        outer, c = self._card(left, "3. Xuất và gửi")
        outer.pack(fill="x", pady=(10, 0), expand=False)
        r1 = ttk.Frame(c, style="Card.TFrame")
        r1.grid(row=1, column=0, columnspan=2, sticky="w", pady=2)
        ttk.Label(r1, text="Loại file", style="L.TLabel").pack(side="left", padx=(0, 10))
        ttk.Radiobutton(r1, text="JPG", value="jpg", variable=self.fmt, style="C.TRadiobutton").pack(side="left")
        ttk.Radiobutton(r1, text="PNG (rất nặng)", value="png", variable=self.fmt, style="C.TRadiobutton"
                        ).pack(side="left", padx=(10, 0))
        ttk.Label(c, text="Kích thước", style="L.TLabel").grid(row=2, column=0, sticky="w", pady=4, padx=(0, 10))
        ttk.Combobox(c, textvariable=self.size_lbl, values=[l for _, l in SIZES], state="readonly", width=30
                     ).grid(row=2, column=1, sticky="w", pady=4)
        self.send_box = ttk.Checkbutton(c, text=f"Lấy link Drive + gửi mail tới {self.cfg['mail_to']}",
                                        variable=self.send, style="C.TCheckbutton")
        self.send_box.grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 2))
        ttk.Label(c, text="Gửi thêm tới", style="M.TLabel").grid(row=4, column=0, sticky="w", padx=(22, 10))
        ttk.Entry(c, textvariable=self.v["mail"], width=30).grid(row=4, column=1, sticky="we")
        c.columnconfigure(1, weight=1)

        bar = ttk.Frame(right, style="Bg.TFrame")      # nút chạy nằm trên cùng cột phải: luôn thấy, kể cả màn hình nhỏ
        bar.pack(fill="x", pady=(0, 10))
        self.btn = ttk.Button(bar, text="▶  RUN", style="Run.TButton", command=self._start)
        self.btn.pack(side="left", fill="x", expand=True)
        self.pause_btn = ttk.Button(bar, text="⏸ TẠM DỪNG", style="Pause.TButton", command=self._pause, state="disabled")
        self.pause_btn.pack(side="left", padx=(8, 0))
        self.stop_btn = ttk.Button(bar, text="■ HỦY", style="Stop.TButton", command=self._stop, state="disabled")
        self.stop_btn.pack(side="left", padx=(8, 0))

        # Tiến độ + nhật ký từng bước
        outer2, c2 = self._card(right)
        outer2.pack(fill="both", expand=True)
        self.status = ttk.Label(c2, text="Sẵn sàng", style="L.TLabel")
        self.status.pack(anchor="w")
        self.pb = ttk.Progressbar(c2, mode="determinate", style="Sky.Horizontal.TProgressbar")
        self.pb.pack(fill="x", pady=(6, 8))
        ttk.Label(c2, text="Nhật ký từng bước (dòng mới nhất ở dưới)", style="M.TLabel").pack(anchor="w")
        box = ttk.Frame(c2, style="Card.TFrame")
        box.pack(fill="both", expand=True, pady=(4, 0))
        sb = ttk.Scrollbar(box, orient="vertical")
        self.log = tk.Text(box, height=10, width=60, state="disabled", bg="#F7F9FC", fg=INK, relief="flat",
                           font=("Consolas", 9), padx=8, pady=6, wrap="word", yscrollcommand=sb.set)
        sb.configure(command=self.log.yview)
        sb.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)
        self.log.tag_configure("warn", foreground="#B45309")
        self.log.tag_configure("err", foreground="#DC2626")
        self.log.tag_configure("head", foreground=NAVY, font=("Consolas", 9, "bold"))
        self._opt_changed()
        self._place_changed(switch=False)

    def _opt_changed(self):
        on = self.o["filter"].get()
        self.keep_entry.configure(state="normal" if on else "disabled")
        self.keep_box.configure(state="readonly" if on else "disabled")
        self.style_box.configure(state="readonly" if self.o["color"].get() else "disabled")
        self.sample_box.configure(state="normal" if self.o["color"].get() else "disabled")

    def _place_changed(self, switch=True):
        """Đổi nơi xuất: mỗi nơi nhớ thư mục riêng. Xuất trên máy thì không có link Drive để gửi."""
        p = self.place.get()
        if switch:
            prev, cur = ("drive" if p == "local" else "local"), self.v["out"].get().strip()
            from .gdrive import drive_parts
            if cur and bool(drive_parts(cur)) == (prev == "drive"):      # chỉ nhớ thư mục đúng loại của nơi vừa rời
                self.outs[prev] = cur
            self.v["out"].set(self.outs[p])
        if p == "drive":
            self.send_box.configure(state="normal")
            self.place_hint.configure(text="Ảnh nằm trong Google Drive của bạn → lấy được link gửi đi.")
        else:
            self.send_box.configure(state="disabled")
            self.place_hint.configure(text="Lưu thẳng vào máy, không cần mạng. Không lấy link / gửi mail.")

    def _pick(self, key):
        start = self.v[key].get()
        while start and not os.path.isdir(start):              # thư mục gợi ý chưa có: mở ở thư mục cha gần nhất
            up = os.path.dirname(start)
            start = up if up != start else ""
        d = filedialog.askdirectory(initialdir=start or None)
        if d:
            self.v[key].set(os.path.normpath(d))

    def _write(self, msg, stamp=True):
        tag = ("err" if msg.lstrip("[0123456789/] ").startswith("✖") or "LỖI" in msg else
               "warn" if "⚠" in msg or msg.lstrip().startswith(("LOẠI", "■")) else
               "head" if msg.startswith(("BƯỚC", "==", "✔")) else "")
        at_end = self.log.yview()[1] > 0.98            # đang xem dòng cuối thì cuộn theo; đang kéo lên đọc thì giữ nguyên
        self.log.configure(state="normal")
        self.log.insert("end", (f"{datetime.now():%H:%M:%S}  " if stamp else "") + msg + "\n", tag)
        if at_end:
            self.log.see("end")
        self.log.configure(state="disabled")

    def _busy(self, on):
        self.btn.configure(state="disabled" if on else "normal")
        self.pause_btn.configure(state="normal" if on else "disabled", text="⏸ TẠM DỪNG")
        self.stop_btn.configure(state="normal" if on else "disabled")

    def _start(self):
        v = {k: x.get().strip() for k, x in self.v.items()}
        if not os.path.isdir(v["inp"]):
            return messagebox.showwarning(APP_NAME, "Hãy chọn thư mục ảnh gốc (thư mục đang nhập không tồn tại).")
        place = self.place.get()
        from .gdrive import drive_parts, status
        if not v["out"]:
            return messagebox.showwarning(APP_NAME, "Hãy chọn thư mục xuất.")
        if place == "drive" and not drive_parts(v["out"]):
            return messagebox.showwarning(APP_NAME, "Bạn đang chọn xuất ra Google Drive nhưng thư mục xuất không nằm trong "
                                          "Google Drive (My Drive).\nChọn lại thư mục trong ổ Google Drive, hoặc đổi sang "
                                          "'Trên máy (offline)'.")
        if not os.path.isdir(v["out"]):
            if not os.path.isdir(os.path.splitdrive(v["out"])[0] + os.sep):
                return messagebox.showwarning(APP_NAME, "Ổ đĩa của thư mục xuất không tồn tại. Hãy chọn lại thư mục xuất.")
            if not messagebox.askyesno(APP_NAME, f"Thư mục xuất chưa có:\n{v['out']}\n\nTạo thư mục này?"):
                return
            try:
                os.makedirs(v["out"], exist_ok=True)
            except OSError as e:
                return messagebox.showwarning(APP_NAME, f"Không tạo được thư mục xuất: {e}")
        if not v["event"]:
            return messagebox.showwarning(APP_NAME, "Hãy nhập tên sự kiện.")
        try:
            datetime.strptime(v["date"], "%d-%m-%Y")
        except ValueError:
            return messagebox.showwarning(APP_NAME, "Ngày phải có dạng dd-mm-yyyy.")
        try:
            opt = options(**{k: x.get() for k, x in self.o.items()}, keep=self.keep.get().strip() or "0",
                          keep_unit=self.keep_unit.get(), fmt=self.fmt.get(),
                          size=next(k for k, l in SIZES if l == self.size_lbl.get()),
                          style=next(k for k, l in self.styles if l == self.style_lbl.get()))
        except ValueError as e:
            return messagebox.showwarning(APP_NAME, str(e))
        if not any(opt[k] for k in ("filter", "color", "crop", "retouch")):
            return messagebox.showwarning(APP_NAME, "Hãy tích ít nhất một việc cần làm (lọc, cân màu, crop hoặc retouch).")
        send = self.send.get() and place == "drive"
        if send:
            if not status().startswith("✔"):
                return messagebox.showwarning(APP_NAME, "Chưa kết nối Google nên chưa gửi mail được.\nVào tab "
                                              "'Google Drive & Gmail' để kết nối, hoặc bỏ tích ô gửi mail.")
        if place == "drive" or not drive_parts(v["out"]):
            self.outs[place] = v["out"]
        _save(SETTINGS, {**{k: v[k] for k in ("inp", "out", "event", "mail")}, "send": self.send.get(), "opt": opt,
                         "place": place, "out_local": self.outs["local"], "out_drive": self.outs["drive"]})
        self.ctl = Control()
        self._busy(True)
        self.pb.configure(value=0)
        todo = [n for k, n in (("filter", f"lọc giữ {opt['keep']:g}{' ' if opt['keep_unit'] == 'ảnh' else ''}{opt['keep_unit']}"),
                               ("color", "cân bằng sáng + màu" + (" (có chỉnh mẫu)" if opt["sample"] else "")),
                               ("crop", "crop"), ("retouch", "retouch")) if opt[k]]
        self._write(f"== Bắt đầu: {v['event']} — {', '.join(todo)} → {opt['fmt'].upper()}, xuất "
                    + ("vào Google Drive" if place == "drive" else "trên máy (offline)"))
        threading.Thread(target=self._work, args=(v, opt, send, self.ctl), daemon=True).start()

    def _pause(self):
        """Tạm dừng sau ảnh đang làm; bấm lần nữa để chạy tiếp từ đúng chỗ đó."""
        if not self.ctl:
            return
        if self.ctl.paused:
            self.ctl.resume()
            self.pause_btn.configure(text="⏸ TẠM DỪNG")
            self._write("▶ Tiếp tục.")
        else:
            self.ctl.pause()
            self.pause_btn.configure(text="▶ TIẾP TỤC")
            self._write("⏸ Tạm dừng sau khi xong ảnh đang làm… (bấm TIẾP TỤC để chạy tiếp)")
            self.status.configure(text="⏸ Đang tạm dừng")

    def _stop(self):
        """Hủy lệnh đang chạy: làm xong ảnh hiện tại rồi dừng hẳn, ghi báo cáo phần đã xong, không gửi mail."""
        if self.ctl and messagebox.askyesno(APP_NAME, "Hủy lệnh đang chạy?\n\nẢnh đang làm dở sẽ xong rồi mới dừng. "
                                            "Các ảnh đã xuất vẫn được giữ, không gửi mail."):
            self.ctl.stop()
            self.stop_btn.configure(state="disabled")
            self.pause_btn.configure(state="disabled")
            self._write("■ Đang hủy… (chờ xong ảnh hiện tại)")

    def _close(self):
        if self.ctl and not messagebox.askyesno(APP_NAME, "Đang chạy lô ảnh. Đóng app sẽ hủy lệnh đang chạy.\nĐóng?"):
            return
        if self.ctl:
            self.ctl.stop()
        self.destroy()

    def _work(self, v, opt, send, ctl):
        log = lambda m: self.q.put(("log", m))
        try:
            prog = lambda i, n, m: self.q.put(("prog", i, n, m))
            dest, rep, s = run(v["inp"], v["out"], v["event"], v["date"], opt, prog, log, ctl,
                               tuner=lambda cases: self._tune(cases, ctl))
            mm, ss = divmod(s["seconds"], 60)
            if s["stopped"]:
                self.q.put(("stopped", f"■ ĐÃ HỦY: xuất xong {s['done']}/{s['kept']} ảnh (không gửi mail).\n"
                                       f"Thư mục: {dest}\nBáo cáo: {rep}"))
                return
            msg = (f"✔ XONG sau {mm} phút {ss} giây: tìm thấy {s['total']} ảnh, giữ {s['kept']}, đã xuất {s['done']}.\n"
                   f"Thư mục: {dest}\nBáo cáo: {rep}")
            if s["done"] < s["kept"]:
                msg += f"\n⚠ {s['kept'] - s['done']} ảnh lỗi khi chỉnh — xem cột reason trong báo cáo."
            if send and s["done"]:
                from .gdrive import share_and_mail
                log("Lấy link Google Drive và gửi mail…")
                to = [self.cfg["mail_to"]] + [m.strip() for m in v["mail"].replace(";", ",").split(",")
                                             if "@" in m and m.strip() != self.cfg["mail_to"]]
                try:
                    link = share_and_mail(dest, s["done"], v["event"], to, log, cancel=lambda: ctl.stopped)
                    msg += f"\nLink Drive: {link}\nĐã gửi mail tới: {', '.join(to)}"
                except Exception as e:      # ảnh đã xuất xong: lỗi gửi không được làm mất kết quả
                    msg += f"\n⚠ Ảnh đã xuất xong nhưng CHƯA gửi được link/mail: {e}"
            self.q.put(("done", msg))
        except Stopped as e:
            self.q.put(("stopped", "■ " + str(e)))
        except Exception as e:
            traceback.print_exc()
            self.q.put(("err", f"✖ LỖI: {e}"))

    def _tune(self, cases, ctl):
        """Gọi từ luồng chạy nền: mở cửa sổ chỉnh mẫu trên luồng giao diện và chờ chủ dự án bấm Áp dụng / Bỏ qua."""
        box = {"ev": threading.Event(), "res": None}
        self.q.put(("tune", cases, box))
        while not box["ev"].wait(0.3):
            if ctl.stopped:
                return "stop"
        return box["res"]

    def _open_tuner(self, cases, box):
        def done(res):
            box["res"] = res
            box["ev"].set()
            self.status.configure(text="Đang chỉnh cả lô theo mẫu…" if res else "Đang chỉnh cả lô (tự động)…")
        try:
            from .tuner import TuneWindow
            self.status.configure(text="Đang chờ bạn chỉnh mẫu…")
            TuneWindow(self, cases, done)
        except Exception as e:                           # cửa sổ mẫu lỗi thì không được làm hỏng cả lô
            traceback.print_exc()
            self._write(f"⚠ Không mở được cửa sổ chỉnh mẫu ({e}) — app tự chỉnh toàn bộ.")
            done(None)

    def _poll(self):
        try:
            for _ in range(400):                       # mỗi nhịp xử lý tối đa 400 dòng -> giao diện không đơ
                m = self.q.get_nowait()
                if m[0] == "log":
                    self._write(m[1])
                elif m[0] == "tune":
                    self._open_tuner(m[1], m[2])
                elif m[0] == "prog":
                    _, i, n, msg = m
                    self.pb.configure(maximum=max(n, 1), value=i)
                    if not (self.ctl and self.ctl.paused):
                        self.status.configure(text=f"{msg}  ({i}/{n})")
                else:
                    self._write(m[1])
                    self.status.configure(text={"done": "✔ Hoàn tất", "stopped": "■ Đã hủy"}.get(m[0], "✖ Lỗi"))
                    self.ctl = None
                    self._busy(False)
                    if m[0] == "err":
                        messagebox.showerror(APP_NAME, m[1])
                    if self.newver:                   # có bản mới chờ sẵn -> giờ đã rảnh, mời cập nhật
                        self.after(500, lambda: self._offer(self.newver))
        except queue.Empty:
            pass
        self.after(100, self._poll)

    # ---------- Tab Google ----------
    def _tab_google(self, nb):
        from .gdrive import CRED, status
        f = ttk.Frame(nb, style="Bg.TFrame", padding=(0, 12, 0, 0))
        nb.add(f, text="  Google Drive & Gmail  ")
        outer, c = self._card(f, "Kết nối Google (làm 1 lần trên mỗi máy)")
        outer.pack(fill="both", expand=True)
        steps = ("1. Vào console.cloud.google.com → tạo Project (miễn phí).\n"
                 "2. APIs & Services → Library: bật Google Drive API và Gmail API.\n"
                 "3. OAuth consent screen: External, thêm Gmail của bạn vào Test users.\n"
                 "4. Credentials → Create credentials → OAuth client ID → Desktop app → Download JSON.\n"
                 f"5. Đổi tên file thành credentials.json, chép vào:\n    {CRED}\n"
                 "6. Bấm “Kết nối Google” → đăng nhập và cho phép trên trình duyệt.")
        ttk.Label(c, text=steps, style="M.TLabel", justify="left").grid(row=1, column=0, sticky="w")
        self.gstat = ttk.Label(c, text=status(), style="L.TLabel")
        self.gstat.grid(row=2, column=0, sticky="w", pady=12)
        ttk.Button(c, text="Kết nối Google", style="Pick.TButton", command=self._connect).grid(row=3, column=0, sticky="w")

    def _connect(self):
        from .gdrive import creds, status

        def go():
            try:
                creds(interactive=True)
                self.after(0, lambda: self.gstat.configure(text=status()))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror(APP_NAME, str(e)))
        threading.Thread(target=go, daemon=True).start()

    # ---------- Tab feedback ----------
    def _tab_feedback(self, nb):
        f = ttk.Frame(nb, style="Bg.TFrame", padding=(0, 12, 0, 0))
        nb.add(f, text="  Feedback  ")
        outer, c = self._card(f, "Ghi chú cải tiến cho hệ thống")
        outer.pack(fill="both", expand=True)
        self.fb = tk.Text(c, height=5, bg="#F7F9FC", relief="flat", font=(FONT, 10), padx=8, pady=6)
        self.fb.grid(row=1, column=0, sticky="we")
        ttk.Button(c, text="Lưu feedback", style="Pick.TButton", command=self._save_fb).grid(row=2, column=0, sticky="e", pady=8)
        self.fb_list = tk.Listbox(c, relief="flat", bg="#F7F9FC", font=(FONT, 9), highlightthickness=0)
        self.fb_list.grid(row=3, column=0, sticky="nsew")
        c.columnconfigure(0, weight=1)
        c.rowconfigure(3, weight=1)
        self._show_fb()

    def _save_fb(self):
        txt = self.fb.get("1.0", "end").strip()
        if not txt:
            return
        data = _load(FB_FILE, [])
        data.append({"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "version": APP_NAME,
                     "note": txt, "done": False})
        _save(FB_FILE, data)
        self.fb.delete("1.0", "end")
        self._show_fb()

    def _show_fb(self):
        self.fb_list.delete(0, "end")
        for x in reversed(_load(FB_FILE, [])):
            self.fb_list.insert("end", f"[{x['time']}] {'✔ ' if x.get('done') else ''}{x['note'][:110]}")


def main():
    try:   # chữ nét trên màn hình độ phân giải cao
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    app = App()
    k = app.winfo_fpixels("1i") / 96
    sw, sh = app.winfo_screenwidth(), app.winfo_screenheight()
    w, h = min(int(1180 * k), sw - 40), min(int(760 * k), sh - 90)      # luôn vừa màn hình (kể cả laptop nhỏ)
    app.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 2 - 20)}")
    app.minsize(min(int(980 * k), w), min(int(600 * k), h))
    app.mainloop()
