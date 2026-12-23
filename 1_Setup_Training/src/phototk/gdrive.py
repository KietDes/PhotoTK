"""Bước 3 — Lấy link Google Drive công khai của thư mục xuất + gửi Gmail (Google API miễn phí, OAuth 1 lần)."""
import os, re, time, base64
from email.mime.text import MIMEText

from . import ROOT

GDIR = os.path.join(ROOT, "google")
CRED = os.path.join(GDIR, "credentials.json")
TOKEN = os.path.join(GDIR, "token.json")
SCOPES = ["https://www.googleapis.com/auth/drive", "https://www.googleapis.com/auth/gmail.send"]
FOLDER = "application/vnd.google-apps.folder"


def status():
    if not os.path.exists(CRED):
        return "✖ Chưa có credentials.json"
    return "✔ Đã kết nối Google" if os.path.exists(TOKEN) else "• Có credentials.json — bấm Kết nối Google"


def creds(interactive=False):
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    c = Credentials.from_authorized_user_file(TOKEN, SCOPES) if os.path.exists(TOKEN) else None
    if c and c.expired and c.refresh_token:
        try:
            c.refresh(Request())
        except Exception:
            c = None
    if not c or not c.valid:
        if not os.path.exists(CRED):
            raise RuntimeError(f"Chưa có file {CRED}. Xem tab 'Google Drive & Gmail'.")
        if not interactive:
            raise RuntimeError("Chưa kết nối Google: vào tab 'Google Drive & Gmail' bấm 'Kết nối Google'.")
        from google_auth_oauthlib.flow import InstalledAppFlow
        c = InstalledAppFlow.from_client_secrets_file(CRED, SCOPES).run_local_server(port=0)
    os.makedirs(GDIR, exist_ok=True)
    with open(TOKEN, "w", encoding="utf-8") as f:
        f.write(c.to_json())
    return c


def drive_parts(local):
    """'G:\\My Drive\\A\\B' -> ['A', 'B'] (Google Drive for Desktop). None nếu không nằm trong My Drive."""
    m = re.match(r"^[A-Za-z]:[\\/](?:My Drive|Drive của tôi)[\\/](.+)$", os.path.abspath(local))
    return [p for p in re.split(r"[\\/]", m.group(1)) if p] if m else None


def drive_root():
    """Thư mục My Drive của Google Drive for Desktop trên máy này ('G:\\My Drive'), hoặc None nếu chưa cài/chưa đăng nhập."""
    for d in "GHIJKLMNOPQRSTUVWXYZDEF":
        for name in ("My Drive", "Drive của tôi"):
            p = f"{d}:\\{name}"
            try:
                if os.path.isdir(p):
                    return p
            except OSError:
                pass
    return None


def _find(svc, parts):
    parent = "root"
    for name in parts:
        q = (f"name = '{name.replace(chr(92), chr(92) * 2).replace(chr(39), chr(92) + chr(39))}' and "
             f"'{parent}' in parents and mimeType = '{FOLDER}' and trashed = false")
        res = svc.files().list(q=q, fields="files(id)", pageSize=5).execute().get("files", [])
        if not res:
            return None
        parent = res[0]["id"]
    return parent


def _count(svc, fid):
    n, tok = 0, None
    while True:
        r = svc.files().list(q=f"'{fid}' in parents and trashed = false", fields="nextPageToken, files(id)",
                             pageSize=1000, pageToken=tok).execute()
        n += len(r.get("files", []))
        tok = r.get("nextPageToken")
        if not tok:
            return n


def share_and_mail(dest, n_files, event, to, log=print, timeout=3600, cancel=None):
    parts = drive_parts(dest)
    if not parts:
        raise RuntimeError("Thư mục xuất không nằm trong Google Drive (My Drive) nên không lấy được link.")
    from googleapiclient.discovery import build
    c = creds()
    drive = build("drive", "v3", credentials=c, cache_discovery=False)
    log("Chờ Google Drive đồng bộ ảnh lên mây...")
    t0, fid = time.time(), None
    while time.time() - t0 < timeout:
        fid = _find(drive, parts)
        done = _count(drive, fid) if fid else 0
        if fid and done >= n_files:
            break
        log(f"  Drive đã đồng bộ {done}/{n_files} ảnh…")
        for _ in range(20):                          # chờ 20 giây nhưng vẫn nghe nút Hủy
            if cancel and cancel():
                raise RuntimeError("Đã hủy khi đang chờ Google Drive đồng bộ (ảnh đã xuất xong, chưa gửi mail).")
            time.sleep(1)
    else:
        raise RuntimeError("Hết thời gian chờ Drive đồng bộ. Kiểm tra Google Drive for Desktop rồi chạy lại.")
    drive.permissions().create(fileId=fid, body={"type": "anyone", "role": "reader"}).execute()
    link = drive.files().get(fileId=fid, fields="webViewLink").execute()["webViewLink"]
    log("Link: " + link)

    body = f"HÌNH ẢNH SỰ KIỆN: {event}\nLINK HÌNH ẢNH: {link}\nNGƯỜI GỬI: PhotoTK\n"
    msg = MIMEText(body, "plain", "utf-8")
    msg["to"] = ", ".join(to) if isinstance(to, (list, tuple)) else to
    msg["subject"] = f"[PhotoTK] Hình ảnh sự kiện {event}"
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    build("gmail", "v1", credentials=c, cache_discovery=False).users().messages().send(
        userId="me", body={"raw": raw}).execute()
    log("Đã gửi mail tới " + msg["to"])
    return link
