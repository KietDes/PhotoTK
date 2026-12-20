"""Giao diện PhotoTK theo bộ nhận diện TKUP (tkinter, không cần cài thêm)."""
import os, json, queue, threading, traceback
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from . import APP_NAME, VERSION, ROOT, load_config
from .filter import run, Stopped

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
        self.geometry("940x840")
        self.minsize(820, 640)
        self.configure(bg=BG)
        self.q = queue.Queue()
        st = _load(SETTINGS, {})
        self.cfg = load_config()
        self.v = {k: tk.StringVar(value=st.get(k, "")) for k in ("inp", "out", "event", "mail")}
        self.v["date"] = tk.StringVar(value=datetime.now().strftime("%d-%m-%Y"))
        self.send = tk.BooleanVar(value=st.get("send", True))
        self.mode = tk.StringVar(value=st.get("mode", "filter"))
        self.v["target"] = tk.StringVar(value=str(st.get("target", "")))
        from .styles import labels, DEFAULT
        self.styles = labels()
        cur = dict(self.styles).get(st.get("style", DEFAULT), dict(self.styles)[DEFAULT])
        self.style_lbl = tk.StringVar(value=cur)
        self._style()
        self._header()
        nb = ttk.Notebook(self, style="T.TNotebook")
        nb.pack(fill="both", expand=True, padx=16, pady=(10, 14))
        self._tab_run(nb)
        self._tab_google(nb)
        self._tab_feedback(nb)
        self.after(100, self._poll)

    # ---------- giao diện chung ----------
    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", font=(FONT, 10), background=BG)
        s.configure("T.TNotebook", background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0))
        s.configure("T.TNotebook.Tab", font=(FONT, 10, "bold"), padding=(18, 8), background=LIGHT,
                    foreground=NAVY, borderwidth=0)
        s.map("T.TNotebook.Tab", background=[("selected", NAVY)], foreground=[("selected", "white")])
        s.configure("Card.TFrame", background=CARD)
        s.configure("Bg.TFrame", background=BG)
        s.configure("L.TLabel", background=CARD, foreground=INK, font=(FONT, 10, "bold"))
        s.configure("M.TLabel", background=CARD, foreground=MUTE, font=(FONT, 9))
        s.configure("H.TLabel", background=CARD, foreground=NAVY, font=(FONT, 12, "bold"))
        s.configure("TEntry", fieldbackground="#FAFBFD", bordercolor="#C9D3E1", lightcolor=SKY, padding=6)
        s.configure("Pick.TButton", font=(FONT, 9, "bold"), background=SKY, foreground="white", borderwidth=0, padding=(12, 6))
        s.map("Pick.TButton", background=[("active", SKY2)])
        s.configure("Run.TButton", font=(FONT, 14, "bold"), background=YEL, foreground=INK, borderwidth=0, padding=(10, 12))
        s.map("Run.TButton", background=[("active", YEL2), ("disabled", "#E5E7EB")])
        s.configure("Stop.TButton", font=(FONT, 14, "bold"), background="#DC2626", foreground="white", borderwidth=0,
                    padding=(10, 12))
        s.map("Stop.TButton", background=[("active", "#B91C1C"), ("disabled", "#E5E7EB")],
              foreground=[("disabled", "#9CA3AF")])
        s.configure("Sky.Horizontal.TProgressbar", troughcolor=LIGHT, background=SKY, bordercolor=LIGHT,
                    lightcolor=SKY, darkcolor=SKY, thickness=14)
        s.configure("C.TCheckbutton", background=CARD, foreground=INK)
        s.configure("C.TRadiobutton", background=CARD, foreground=INK)

    def _header(self):
        logo_bg = "#02317A"
        self._logo = None
        try:
            from PIL import Image, ImageTk
            im = Image.open(os.path.join(ASSETS, "logo_dark.png")).convert("RGB")
            logo_bg = "#%02x%02x%02x" % im.getpixel((2, 2))
            im.thumbnail((84, 84))
            self._logo = ImageTk.PhotoImage(im)
        except Exception:
            pass
        h = tk.Frame(self, bg=logo_bg, height=96)
        h.pack(fill="x")
        if self._logo:
            tk.Label(h, image=self._logo, bg=logo_bg).pack(side="left", padx=(18, 10), pady=6)
        t = tk.Frame(h, bg=logo_bg)
        t.pack(side="left", pady=10)
        tk.Label(t, text="PhotoTK", font=(FONT, 22, "bold"), fg="white", bg=logo_bg).pack(anchor="w")
        tk.Label(t, text="Lọc  •  Chỉnh  •  Gửi ảnh sự kiện tự động", font=(FONT, 10, "bold"),
                 fg=YEL, bg=logo_bg).pack(anchor="w")
        tk.Label(h, text=f"v{VERSION}", font=(FONT, 11, "bold"), fg=NAVY, bg=YEL, padx=10, pady=3
                 ).pack(side="right", padx=18)
        self.upd = tk.Button(h, font=(FONT, 10, "bold"), fg=INK, bg=YEL, activebackground=YEL2, relief="flat",
                             padx=12, pady=4, cursor="hand2", command=self._update)
        threading.Thread(target=self._check_update, daemon=True).start()
        tk.Frame(self, bg=YEL, height=4).pack(fill="x")

    def _check_update(self):
        from .updater import check
        r = check()
        if r:
            self.newver = r
            self.after(0, lambda: (self.upd.configure(text=f"⬆  Cập nhật v{r[0]}"), self.upd.pack(side="right")))

    def _update(self):
        ver, url = self.newver
        self.upd.configure(text="Đang cập nhật…", state="disabled")

        def go():
            try:
                from .updater import apply
                ok = apply(url)
            except Exception as e:
                ok = e
            self.after(0, lambda: self._updated(ver, ok))
        threading.Thread(target=go, daemon=True).start()

    def _updated(self, ver, ok):
        import sys, subprocess
        if ok is True:
            messagebox.showinfo(APP_NAME, f"Đã cập nhật lên v{ver}. PhotoTK sẽ mở lại.")
            subprocess.Popen([sys.executable, "-E", "-s", "-m", "phototk"], cwd=os.path.join(ROOT, "app"))
            self.destroy()
        elif ok is False:
            messagebox.showinfo(APP_NAME, f"Bản v{ver} cần bộ cài mới: tải tại\nhttps://github.com/KietDes/PhotoTK/releases")
        else:
            messagebox.showerror(APP_NAME, f"Không cập nhật được: {ok}")
        self.upd.configure(text=f"⬆  Cập nhật v{ver}", state="normal")

    def _card(self, parent, title=None):
        outer = ttk.Frame(parent, style="Bg.TFrame")
        c = ttk.Frame(outer, style="Card.TFrame", padding=16)
        c.pack(fill="both", expand=True)
        if title:
            ttk.Label(c, text=title, style="H.TLabel").grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
        return outer, c

    # ---------- Tab chạy ----------
    def _tab_run(self, nb):
        f = ttk.Frame(nb, style="Bg.TFrame", padding=(0, 12, 0, 0))
        nb.add(f, text="  Chạy  ")
        outer, c = self._card(f, "Thông tin sự kiện")
        outer.pack(fill="x")
        rows = [("Thư mục ảnh gốc", "inp", True), ("Thư mục xuất (Google Drive)", "out", True),
                ("Tên sự kiện", "event", False), ("Ngày (dd-mm-yyyy)", "date", False),
                ("Gửi thêm tới (tùy chọn)", "mail", False)]
        for i, (lbl, key, browse) in enumerate(rows, 1):
            ttk.Label(c, text=lbl, style="L.TLabel").grid(row=i, column=0, sticky="w", pady=5, padx=(0, 12))
            ttk.Entry(c, textvariable=self.v[key]).grid(row=i, column=1, sticky="we", pady=5)
            if browse:
                ttk.Button(c, text="Chọn…", style="Pick.TButton",
                           command=lambda k=key: self._pick(k)).grid(row=i, column=2, padx=(8, 0))
        ttk.Checkbutton(c, text=f"Lấy link Google Drive và gửi mail tới {self.cfg['mail_to']} khi xong", variable=self.send,
                        style="C.TCheckbutton").grid(row=6, column=1, sticky="w", pady=(4, 0))
        c.columnconfigure(1, weight=1)

        # Chế độ xử lý
        ttk.Label(c, text="Chế độ", style="L.TLabel").grid(row=7, column=0, sticky="nw", pady=(10, 0), padx=(0, 12))
        m = ttk.Frame(c, style="Card.TFrame")
        m.grid(row=7, column=1, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Radiobutton(m, text="Lọc tự động + chỉnh (giữ 30–45% ảnh đẹp nhất)", value="filter", variable=self.mode,
                        style="C.TRadiobutton", command=self._mode_changed).grid(row=0, column=0, columnspan=3, sticky="w")
        ttk.Radiobutton(m, text="Lọc + chỉnh đủ số ảnh:", value="target", variable=self.mode,
                        style="C.TRadiobutton", command=self._mode_changed).grid(row=1, column=0, sticky="w")
        self.target_entry = ttk.Entry(m, textvariable=self.v["target"], width=7)
        self.target_entry.grid(row=1, column=1, sticky="w", padx=6)
        ttk.Label(m, text="ảnh (tối thiểu, chọn ảnh đẹp nhất)", style="M.TLabel").grid(row=1, column=2, sticky="w")
        ttk.Radiobutton(m, text="Chỉnh hết tất cả (không lọc)", value="all", variable=self.mode,
                        style="C.TRadiobutton", command=self._mode_changed).grid(row=2, column=0, columnspan=3, sticky="w")
        ttk.Radiobutton(m, text="Chỉ retouch da (giữ nguyên màu, không crop, không lọc)", value="retouch",
                        variable=self.mode, style="C.TRadiobutton",
                        command=self._mode_changed).grid(row=3, column=0, columnspan=3, sticky="w")
        self._mode_changed()

        ttk.Label(c, text="Kiểu chỉnh", style="L.TLabel").grid(row=8, column=0, sticky="w", pady=(10, 0), padx=(0, 12))
        ttk.Combobox(c, textvariable=self.style_lbl, values=[l for _, l in self.styles], state="readonly",
                     width=42).grid(row=8, column=1, sticky="w", pady=(10, 0))

        bar = ttk.Frame(f, style="Bg.TFrame")
        bar.pack(fill="x", pady=12)
        self.stop_ev = threading.Event()
        self.btn = ttk.Button(bar, text="▶   RUN", style="Run.TButton", command=self._start)
        self.btn.pack(side="left", fill="x", expand=True)
        self.stop_btn = ttk.Button(bar, text="■  DỪNG", style="Stop.TButton", command=self._stop, state="disabled")
        self.stop_btn.pack(side="left", padx=(10, 0))

        outer2, c2 = self._card(f)
        outer2.pack(fill="both", expand=True)
        self.status = ttk.Label(c2, text="Sẵn sàng", style="L.TLabel")
        self.status.pack(anchor="w")
        self.pb = ttk.Progressbar(c2, mode="determinate", style="Sky.Horizontal.TProgressbar")
        self.pb.pack(fill="x", pady=(6, 10))
        self.log = tk.Text(c2, height=8, state="disabled", bg="#F7F9FC", fg=INK, relief="flat",
                           font=("Consolas", 9), padx=8, pady=6)
        self.log.pack(fill="both", expand=True)

    def _mode_changed(self):
        self.target_entry.configure(state="normal" if self.mode.get() == "target" else "disabled")

    def _pick(self, key):
        d = filedialog.askdirectory(initialdir=self.v[key].get() or None)
        if d:
            self.v[key].set(os.path.normpath(d))

    def _write(self, msg):
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _start(self):
        v = {k: x.get().strip() for k, x in self.v.items()}
        if not os.path.isdir(v["inp"]) or not os.path.isdir(v["out"]) or not v["event"]:
            messagebox.showwarning(APP_NAME, "Hãy chọn thư mục ảnh gốc, thư mục xuất và nhập tên sự kiện.")
            return
        try:
            datetime.strptime(v["date"], "%d-%m-%Y")
        except ValueError:
            messagebox.showwarning(APP_NAME, "Ngày phải có dạng dd-mm-yyyy.")
            return
        mode, target = self.mode.get(), None
        if mode == "target":
            try:
                target = int(v["target"])
                assert target > 0
            except (ValueError, AssertionError):
                messagebox.showwarning(APP_NAME, "Nhập số ảnh cần giữ (số nguyên lớn hơn 0).")
                return
        v["mode"], v["n"] = mode, target
        v["style"] = next(k for k, l in self.styles if l == self.style_lbl.get())
        _save(SETTINGS, {**{k: v[k] for k in ("inp", "out", "event", "mail")}, "send": self.send.get(),
                         "mode": mode, "target": target or v["target"], "style": v["style"]})
        self.btn.configure(state="disabled")
        self.stop_ev.clear()
        self.stop_btn.configure(state="normal")
        label = {"filter": "lọc tự động", "target": f"lọc đủ {target} ảnh", "all": "chỉnh hết, không lọc",
                 "retouch": "chỉ retouch"}[mode] \
            + ", " + self.style_lbl.get()
        self._write(f"== {datetime.now():%H:%M:%S} Bắt đầu: {v['event']} ({label})")
        threading.Thread(target=self._work, args=(v, self.send.get()), daemon=True).start()

    def _stop(self):
        """Dừng lệnh đang chạy: làm xong ảnh hiện tại rồi dừng, ghi báo cáo phần đã xong, không gửi mail."""
        if messagebox.askyesno(APP_NAME, "Dừng lệnh đang chạy?\nẢnh đang làm dở sẽ xong rồi mới dừng; "
                                         "các ảnh đã chỉnh vẫn được giữ."):
            self.stop_ev.set()
            self.stop_btn.configure(state="disabled")
            self._write("■ Đang dừng… (chờ xong ảnh hiện tại)")

    def _work(self, v, send):
        log = lambda m: self.q.put(("log", m))
        try:
            prog = lambda i, n, m: self.q.put(("prog", i, n, m))
            dest, rep, s = run(v["inp"], v["out"], v["event"], v["date"], prog, log=log, mode=v["mode"],
                               target=v["n"], style=v["style"], stop=self.stop_ev.is_set)
            if s.get("stopped"):
                self.q.put(("stopped", f"■ ĐÃ DỪNG: chỉnh xong {s['done']}/{s['kept']} ảnh (không gửi mail).\n"
                                       f"Thư mục: {dest}\nBáo cáo: {rep}"))
                return
            msg = (f"Xong: tìm thấy {s['total']} ảnh, giữ {s['kept']}, đã xuất {s['done']} (cứu thêm {s['rescued']}).\n"
                   f"Thư mục: {dest}\nBáo cáo: {rep}")
            if s["done"] < s["kept"]:
                msg += f"\n⚠ {s['kept'] - s['done']} ảnh lỗi khi chỉnh — xem cột reason trong báo cáo."
            if send:
                from .gdrive import share_and_mail
                n = len([x for x in os.listdir(dest) if x.lower().endswith(".jpg")])
                to = [self.cfg["mail_to"]] + [m.strip() for m in v["mail"].replace(";", ",").split(",")
                                             if "@" in m and m.strip() != self.cfg["mail_to"]]
                link = share_and_mail(dest, n, v["event"], to, log)
                msg += f"\nLink Drive: {link}\nĐã gửi mail tới: {', '.join(to)}"
            self.q.put(("done", msg))
        except Stopped as e:
            self.q.put(("stopped", "■ " + str(e)))
        except Exception as e:
            traceback.print_exc()
            self.q.put(("err", str(e)))

    def _poll(self):
        try:
            while True:
                m = self.q.get_nowait()
                if m[0] == "log":
                    self._write(m[1])
                elif m[0] == "prog":
                    _, i, n, msg = m
                    self.pb.configure(maximum=n, value=i)
                    self.status.configure(text=f"{msg}  ({i}/{n})")
                else:
                    self._write(m[1])
                    self.status.configure(text={"done": "✔ Hoàn tất", "stopped": "■ Đã dừng"}.get(m[0], "✖ Lỗi"))
                    self.btn.configure(state="normal")
                    self.stop_btn.configure(state="disabled")
                    if m[0] == "err":
                        messagebox.showerror(APP_NAME, m[1])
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
    app.geometry(f"{int(940 * k)}x{int(840 * k)}")
    app.minsize(int(820 * k), int(640 * k))
    app.mainloop()
