"""Giao diện PhotoTK (tkinter, không cần cài thêm)."""
import os, json, queue, threading, traceback
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from . import APP_NAME, ROOT
from .filter import run

FB_FILE = os.path.join(ROOT, "feedback", "feedback.json")
SETTINGS = os.path.join(ROOT, "settings.json")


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
        self.geometry("720x560")
        self.q = queue.Queue()
        st = _load(SETTINGS, {})
        self.v = {k: tk.StringVar(value=st.get(k, "")) for k in ("inp", "out", "event", "mail")}
        self.v["date"] = tk.StringVar(value=datetime.now().strftime("%d-%m-%Y"))

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)
        self._tab_run(nb)
        self._tab_feedback(nb)
        self.after(100, self._poll)

    # ---------- Tab chạy ----------
    def _tab_run(self, nb):
        f = ttk.Frame(nb, padding=10)
        nb.add(f, text="Chạy")
        rows = [("Thư mục ảnh gốc", "inp", True), ("Thư mục xuất (Google Drive)", "out", True),
                ("Tên sự kiện", "event", False), ("Ngày (dd-mm-yyyy)", "date", False),
                ("Gmail người nhận", "mail", False)]
        for i, (lbl, key, browse) in enumerate(rows):
            ttk.Label(f, text=lbl).grid(row=i, column=0, sticky="w", pady=4)
            ttk.Entry(f, textvariable=self.v[key], width=60).grid(row=i, column=1, sticky="we", pady=4)
            if browse:
                ttk.Button(f, text="Chọn...", command=lambda k=key: self._pick(k)).grid(row=i, column=2, padx=4)
        f.columnconfigure(1, weight=1)
        self.btn = ttk.Button(f, text="RUN", command=self._start)
        self.btn.grid(row=5, column=1, sticky="we", pady=10)
        self.pb = ttk.Progressbar(f, mode="determinate")
        self.pb.grid(row=6, column=0, columnspan=3, sticky="we")
        self.status = ttk.Label(f, text="Sẵn sàng")
        self.status.grid(row=7, column=0, columnspan=3, sticky="w", pady=4)
        self.log = tk.Text(f, height=12, state="disabled")
        self.log.grid(row=8, column=0, columnspan=3, sticky="nsew")
        f.rowconfigure(8, weight=1)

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
        _save(SETTINGS, {k: v[k] for k in ("inp", "out", "event", "mail")})
        self.btn.configure(state="disabled")
        self._write(f"== {datetime.now():%H:%M:%S} Bắt đầu: {v['event']}")
        threading.Thread(target=self._work, args=(v,), daemon=True).start()

    def _work(self, v):
        try:
            prog = lambda i, n, m: self.q.put(("prog", i, n, m))
            dest, rep, s = run(v["inp"], v["out"], v["event"], v["date"], prog,
                               log=lambda m: self.q.put(("log", m)))
            self.q.put(("done", f"Xong: giữ {s['kept']}/{s['total']} ảnh (cứu thêm {s['rescued']}).\n"
                                f"Thư mục: {dest}\nBáo cáo: {rep}\n"
                                "(v0.2: đã lọc + chỉnh Photoshop + crop + xuất JPG; chưa gửi mail)"))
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
                    self.status.configure(text=f"{msg} ({i}/{n})")
                else:
                    self._write(m[1])
                    self.status.configure(text="Hoàn tất" if m[0] == "done" else "Lỗi")
                    self.btn.configure(state="normal")
                    if m[0] == "err":
                        messagebox.showerror(APP_NAME, m[1])
        except queue.Empty:
            pass
        self.after(100, self._poll)

    # ---------- Tab feedback ----------
    def _tab_feedback(self, nb):
        f = ttk.Frame(nb, padding=10)
        nb.add(f, text="Feedback")
        ttk.Label(f, text="Ghi chú cải tiến cho hệ thống:").pack(anchor="w")
        self.fb = tk.Text(f, height=5)
        self.fb.pack(fill="x", pady=4)
        ttk.Button(f, text="Lưu feedback", command=self._save_fb).pack(anchor="e")
        self.fb_list = tk.Listbox(f)
        self.fb_list.pack(fill="both", expand=True, pady=6)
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
            self.fb_list.insert("end", f"[{x['time']}] {'✔ ' if x.get('done') else ''}{x['note'][:100]}")


def main():
    App().mainloop()
