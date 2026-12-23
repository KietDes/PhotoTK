"""Cập nhật từ xa qua GitHub (repo công khai, không cần tài khoản, không cần tạo Release).
Chủ dự án: tăng VERSION -> commit + tag vX.Y.Z -> push. Máy người dùng: app đọc version.json trên nhánh main,
thấy bản mới thì hỏi 1 câu rồi TỰ tải mã nguồn của đúng tag đó, kiểm tra, thay vào và mở lại app."""
import os, io, json, zipfile, urllib.request

from . import VERSION, ROOT

REPO = "KietDes/PhotoTK"
INFO_URL = f"https://raw.githubusercontent.com/{REPO}/main/1_Setup_Training/version.json"
ZIP_URL = "https://codeload.github.com/" + REPO + "/zip/refs/tags/v{ver}"
PAGE = f"https://github.com/{REPO}"
SRC = "1_Setup_Training/"


def _v(s):
    return tuple(int(x) for x in str(s).lstrip("vV").split(".")[:3])


def _get(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "PhotoTK-updater", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def installed():
    """Đang chạy bản đã cài (có runtime riêng)? Bản dev chạy từ mã nguồn thì không tự cập nhật."""
    return os.path.isdir(os.path.join(ROOT, "runtime")) and os.path.isdir(os.path.join(ROOT, "app", "phototk"))


def check():
    """Thông tin bản mới {"version", "notes", "setup_url"} nếu có bản mới hơn, ngược lại None. Mất mạng -> None."""
    try:
        info = json.loads(_get(INFO_URL, 8).decode("utf-8-sig"))
        return info if _v(info["version"]) > _v(VERSION) else None
    except Exception:
        return None


def apply(info, log=lambda m: None):
    """Tải mã nguồn của tag v<version>, kiểm tra kỹ rồi mới thay. Trả về:
    "ok"    = đã cập nhật xong (cần mở lại app);
    "setup" = bản mới cần thư viện khác -> phải cài lại bằng bộ cài đầy đủ (info["setup_url"]).
    Lỗi giữa chừng -> ném lỗi, bản đang cài KHÔNG bị đụng tới (mọi kiểm tra làm trước khi ghi file)."""
    ver = str(info["version"]).lstrip("vV")
    log(f"Đang tải bản v{ver}…")
    z = zipfile.ZipFile(io.BytesIO(_get(ZIP_URL.format(ver=ver), 180)))
    names = z.namelist()
    init = next((n for n in names if n.endswith(SRC + "src/phototk/__init__.py")), None)
    if not init:
        raise RuntimeError("Gói cập nhật không đúng cấu trúc.")
    base = init[:-len("src/phototk/__init__.py")]                    # ".../1_Setup_Training/"
    if f'VERSION = "{ver}"' not in z.read(init).decode("utf-8"):
        raise RuntimeError(f"Gói tải về không phải bản v{ver}.")
    stamp = os.path.join(ROOT, "runtime", "req.stamp")
    new_req = z.read(base + "requirements.txt").decode("utf-8").replace("\r\n", "\n")
    old_req = open(stamp, encoding="utf-8").read().replace("\r\n", "\n") if os.path.exists(stamp) else ""
    if old_req.strip() != new_req.strip():
        return "setup"
    files = {}                                                       # đường dẫn đích (tương đối ROOT) -> nội dung
    for n in names:
        if n.endswith("/"):
            continue
        if n.startswith(base + "src/phototk/"):
            files["app/phototk/" + n[len(base + "src/phototk/"):]] = z.read(n)
        elif n.startswith(base + "models/"):
            files["models/" + n[len(base + "models/"):]] = z.read(n)
        elif n == base + "style.json":
            files["style.json"] = z.read(n)
    for rel, data in files.items():                                  # mã lỗi cú pháp thì không cài
        if rel.endswith(".py"):
            compile(data, rel, "exec")
    log(f"Đang thay {len(files)} file…")
    for rel, data in files.items():
        dst = os.path.join(ROOT, *rel.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.exists(dst) and os.path.getsize(dst) == len(data):
            with open(dst, "rb") as f:
                if f.read() == data:
                    continue
        tmp = dst + ".new"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, dst)                                         # thay nguyên tử: không có file dở dang
    app = os.path.join(ROOT, "app", "phototk")                       # xóa module của bản cũ không còn dùng
    for d, _, fs in os.walk(app):
        for f in fs:
            rel = "app/phototk/" + os.path.relpath(os.path.join(d, f), app).replace("\\", "/")
            if f.endswith(".py") and rel not in files:
                try:
                    os.remove(os.path.join(d, f))
                except OSError:
                    pass
    return "ok"
