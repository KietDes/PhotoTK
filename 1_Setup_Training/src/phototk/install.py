"""Chạy sau khi chép PhotoTK vào máy: tạo lối tắt Desktop + Start Menu, kiểm tra Photoshop và Google Drive."""
import os, sys, string, winreg

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def shortcut(path, ws):
    s = ws.CreateShortcut(path)
    s.TargetPath = os.path.join(ROOT, "runtime", "pythonw.exe")
    s.Arguments = "-E -s -m phototk"
    s.WorkingDirectory = os.path.join(ROOT, "app")
    s.IconLocation = os.path.join(ROOT, "app", "phototk", "assets", "icon.ico")
    s.Description = "PhotoTK - lọc, chỉnh, gửi ảnh sự kiện"
    s.Save()


def main():
    import comtypes.client as cc
    ws = cc.CreateObject("WScript.Shell", dynamic=True)
    desk = ws.SpecialFolders("Desktop")
    menu = os.path.join(ws.SpecialFolders("Programs"), "PhotoTK")
    os.makedirs(menu, exist_ok=True)
    for p in (os.path.join(desk, "PhotoTK.lnk"), os.path.join(menu, "PhotoTK.lnk")):
        shortcut(p, ws)
    print("[OK] Đã tạo lối tắt PhotoTK trên Desktop và Start Menu")
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "Photoshop.Application"))
        print("[OK] Tìm thấy Adobe Photoshop")
    except OSError:
        print("[!!] CHƯA có Adobe Photoshop: app vẫn lọc + crop + xuất ảnh, nhưng không chỉnh màu bằng Photoshop")
    drives = [f"{d}:\\" for d in string.ascii_uppercase
              if os.path.isdir(f"{d}:\\My Drive") or os.path.isdir(f"{d}:\\Drive của tôi")]
    print("[OK] Google Drive: " + ", ".join(drives) if drives else
          "[!!] Chưa thấy Google Drive for Desktop: cần cài để lấy link Drive và gửi mail")


if __name__ == "__main__":
    main()
