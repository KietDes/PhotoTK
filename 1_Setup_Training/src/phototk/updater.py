"""Cập nhật từ xa qua GitHub Releases (repo công khai, không cần tài khoản).
Chủ dự án phát hành bản mới -> máy người dùng thấy nút "Cập nhật" -> tải gói cập nhật nhỏ và thay mã nguồn."""
import os, io, json, zipfile, urllib.request

from . import VERSION, ROOT

REPO = "KietDes/PhotoTK"
API = f"https://api.github.com/repos/{REPO}/releases/latest"


def _v(s):
    return tuple(int(x) for x in s.lstrip("vV").split(".")[:3])


def check():
    """(version mới, link gói cập nhật) nếu có bản mới hơn, ngược lại None. Không lỗi khi mất mạng."""
    try:
        req = urllib.request.Request(API, headers={"User-Agent": "PhotoTK-updater"})
        with urllib.request.urlopen(req, timeout=6) as r:
            rel = json.load(r)
        ver = rel["tag_name"].lstrip("vV")
        if _v(ver) <= _v(VERSION):
            return None
        url = next((a["browser_download_url"] for a in rel.get("assets", [])
                    if a["name"].startswith("PhotoTK_update_")), None)
        return (ver, url) if url else None
    except Exception:
        return None


def apply(url):
    """Tải gói cập nhật (trong bộ nhớ, không lưu file tạm) và chép đè mã nguồn/model.
    Trả về True nếu xong; False nếu bản mới cần thư viện khác -> phải tải bộ cài đầy đủ."""
    req = urllib.request.Request(url, headers={"User-Agent": "PhotoTK-updater"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = io.BytesIO(r.read())
    with zipfile.ZipFile(data) as z:
        stamp = os.path.join(ROOT, "runtime", "req.stamp")
        new_req = z.read("requirements.txt").decode("utf-8")
        if not os.path.exists(stamp) or open(stamp, encoding="utf-8").read() != new_req:
            return False
        for n in z.namelist():
            if n.endswith("/") or n == "requirements.txt":
                continue
            dst = os.path.join(ROOT, *n.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as f:
                f.write(z.read(n))
    return True
