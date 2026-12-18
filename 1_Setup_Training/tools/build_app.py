"""SETUP / BUILD: học gu màu + đóng gói PhotoTK thành bộ cài.
Kết quả trong TKUP_Photo_Share/:
  PhotoTK_Setup_vX.Y.Z.zip   — bộ cài đầy đủ (giải nén, bấm "Cai dat PhotoTK.bat")
  PhotoTK_update_vX.Y.Z.zip  — gói cập nhật nhỏ (đưa lên GitHub Release để máy người dùng tự cập nhật)
Bản dựng tạm nằm ở %LOCALAPPDATA%\\PhotoTK_build (ngoài Google Drive). Chạy: SETUP.bat  (--full: làm lại runtime)."""
import os, sys, shutil, subprocess, json, zipfile, tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # 1_Setup_Training
OUT = os.path.join(os.path.dirname(HERE), "TKUP_Photo_Share")
STAGE = os.path.join(os.environ.get("LOCALAPPDATA", tempfile.gettempdir()), "PhotoTK_build", "PhotoTK")
RT = os.path.join(STAGE, "runtime")
sys.path.insert(0, os.path.join(HERE, "src"))
SKIP = {"site-packages", "test", "tests", "idlelib", "ensurepip", "lib2to3", "turtledemo", "__pycache__", "venv"}

INSTALL_BAT = r"""@echo off
chcp 65001 >nul
title Cai dat PhotoTK
set "SRC=%~dp0PhotoTK"
set "DST=%USERPROFILE%\PhotoTK"
echo ============================================
echo   CAI DAT PhotoTK v{ver}
echo   Thu muc cai: %DST%
echo ============================================
taskkill /f /fi "WINDOWTITLE eq PhotoTK*" >nul 2>&1
robocopy "%SRC%" "%DST%" /E /NFL /NDL /NJH /NJS /NP >nul
if %errorlevel% geq 8 (echo [LOI] Khong chep duoc file. & pause & exit /b 1)
"%DST%\runtime\python.exe" -E -s -X utf8 "%DST%\app\phototk\install.py"
echo.
echo Cai dat xong. Mo PhotoTK tu Desktop hoac Start Menu.
start "" /d "%DST%\app" "%DST%\runtime\pythonw.exe" -E -s -m phototk
pause
"""

UNINSTALL_BAT = r"""@echo off
chcp 65001 >nul
choice /m "Go cai dat PhotoTK khoi may nay"
if errorlevel 2 exit /b
del "%USERPROFILE%\Desktop\PhotoTK.lnk" >nul 2>&1
rmdir /s /q "%APPDATA%\Microsoft\Windows\Start Menu\Programs\PhotoTK" >nul 2>&1
cd /d "%USERPROFILE%"
rmdir /s /q "%USERPROFILE%\PhotoTK"
"""


def ignore(_, names):
    return [n for n in names if n in SKIP or n.endswith((".pyc", ".chm"))]


def build_runtime():
    py = os.path.dirname(sys.executable)
    print("Tạo runtime Python (đã ký số) từ", py)
    shutil.rmtree(RT, ignore_errors=True)
    os.makedirs(RT)
    for f in os.listdir(py):
        if f.lower().endswith((".exe", ".dll")) and f.lower().startswith(("python", "vcruntime")):
            shutil.copy2(os.path.join(py, f), RT)
    for d in ("DLLs", "Lib", "tcl"):
        shutil.copytree(os.path.join(py, d), os.path.join(RT, d), ignore=ignore)


def install_libs():
    """Cài thư viện khi requirements.txt thay đổi (so với runtime/req.stamp)."""
    req = open(os.path.join(HERE, "requirements.txt"), encoding="utf-8").read()
    stamp = os.path.join(RT, "req.stamp")
    if os.path.exists(stamp) and open(stamp, encoding="utf-8").read() == req:
        return
    sp = os.path.join(RT, "Lib", "site-packages")
    print("Cài thư viện vào runtime...")
    shutil.rmtree(sp, ignore_errors=True)
    pip = [sys.executable, "-m", "pip", "install", "-q", "--no-warn-script-location", "--target", sp]
    subprocess.check_call(pip + ["-r", os.path.join(HERE, "requirements.txt")])
    subprocess.check_call(pip + ["--no-deps", "mediapipe"])   # tránh kéo opencv-contrib/jax nặng
    with open(stamp, "w", encoding="utf-8") as f:
        f.write(req)


def zipdir(zf, folder, arc):
    for d, _, fs in os.walk(folder):
        for f in fs:
            p = os.path.join(d, f)
            zf.write(p, os.path.join(arc, os.path.relpath(p, folder)).replace("\\", "/"))


def main():
    from phototk import VERSION, DEFAULTS
    from phototk.tune import learn_style
    print("Học gu màu từ ảnh mẫu...")
    print(learn_style(os.path.join(HERE, "Data_Training", "6 Preset_hình mẫu tham khảo")))
    if "--full" in sys.argv or not os.path.exists(os.path.join(RT, "pythonw.exe")):
        build_runtime()
    install_libs()

    app = os.path.join(STAGE, "app", "phototk")
    shutil.rmtree(app, ignore_errors=True)
    shutil.copytree(os.path.join(HERE, "src", "phototk"), app, ignore=ignore)
    shutil.copytree(os.path.join(HERE, "models"), os.path.join(STAGE, "models"), dirs_exist_ok=True)
    shutil.copy2(os.path.join(HERE, "style.json"), STAGE)
    with open(os.path.join(STAGE, "config.json"), "w", encoding="utf-8") as f:
        json.dump({"_version": VERSION, "_ghi_chu": "Ghi đè thông số trong 'override', ví dụ {\"jpeg_quality\": 88}. "
                   "Mặc định xem app/phototk/__init__.py (DEFAULTS).", "override": {}}, f, indent=2, ensure_ascii=False)
    with open(os.path.join(STAGE, "PhotoTK.bat"), "w", encoding="ascii", newline="\r\n") as f:
        f.write('@echo off\nstart "" /d "%~dp0app" "%~dp0runtime\\pythonw.exe" -E -s -m phototk\n')
    with open(os.path.join(STAGE, "Go cai dat PhotoTK.bat"), "w", encoding="ascii", newline="\r\n") as f:
        f.write(UNINSTALL_BAT)

    # Kiểm tra runtime: mọi thư viện phải import được
    subprocess.check_call([os.path.join(RT, "python.exe"), "-E", "-s", "-c",
                           "import PIL.Image, cv2, numpy, comtypes, mediapipe, googleapiclient.discovery, "
                           "google_auth_oauthlib.flow; print('Runtime OK, OpenCV', cv2.__version__)"])

    os.makedirs(OUT, exist_ok=True)

    setup = os.path.join(OUT, f"PhotoTK_Setup_v{VERSION}.zip")
    print("Nén bộ cài...")
    with zipfile.ZipFile(setup, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zipdir(zf, STAGE, "PhotoTK")
        zf.writestr("Cai dat PhotoTK.bat", INSTALL_BAT.replace("{ver}", VERSION).replace("\n", "\r\n"))
    upd = os.path.join(OUT, f"PhotoTK_update_v{VERSION}.zip")
    with zipfile.ZipFile(upd, "w", zipfile.ZIP_DEFLATED) as zf:
        zipdir(zf, os.path.join(STAGE, "app"), "app")
        zipdir(zf, os.path.join(STAGE, "models"), "models")
        zf.write(os.path.join(STAGE, "style.json"), "style.json")
        zf.write(os.path.join(HERE, "requirements.txt"), "requirements.txt")
    with open(os.path.join(OUT, "HUONG_DAN.txt"), "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(f"PhotoTK v{VERSION}\n\n"
                f"CÀI ĐẶT (máy mới):\n"
                f"1. Giải nén PhotoTK_Setup_v{VERSION}.zip (chuột phải > Extract All).\n"
                f"2. Bấm đúp 'Cai dat PhotoTK.bat'. App được cài vào thư mục người dùng\\PhotoTK,\n"
                f"   có lối tắt PhotoTK trên Desktop và Start Menu. Không cần quyền Admin, không cần cài Python.\n"
                f"3. Máy cần Adobe Photoshop 2022+ và Google Drive for Desktop.\n"
                f"4. Lần đầu: tab 'Google Drive & Gmail' -> Kết nối Google.\n\n"
                f"CẬP NHẬT: khi chủ dự án phát hành bản mới, app hiện nút 'Cập nhật' ở góc phải -> bấm là xong.\n"
                f"GỠ CÀI ĐẶT: thư mục PhotoTK > 'Go cai dat PhotoTK.bat'.\n")
    # Dọn bản cũ (chỉ giữ bộ cài + gói cập nhật mới nhất). File đang bị app cũ dùng thì bỏ qua.
    keep = {os.path.basename(setup), os.path.basename(upd), "HUONG_DAN.txt"}
    locked = []
    for n in os.listdir(OUT):
        if n in keep:
            continue
        p = os.path.join(OUT, n)
        try:
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
        except OSError:
            locked.append(n)
    if locked:
        print("Chưa dọn được (app cũ đang mở?):", ", ".join(locked), "-> đóng app rồi chạy lại SETUP để dọn.")
    mb = lambda p: round(os.path.getsize(p) / 2**20, 1)
    print(f"Xong PhotoTK v{VERSION}: {setup} ({mb(setup)} MB), {upd} ({mb(upd)} MB)")


if __name__ == "__main__":
    main()
