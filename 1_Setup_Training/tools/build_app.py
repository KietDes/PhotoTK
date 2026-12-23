"""SETUP / BUILD: học gu màu + đóng gói PhotoTK thành bộ cài.
Kết quả: TKUP_Photo_Share/PhotoTK_Setup_vX.Y.Z.zip — bộ cài đầy đủ (giải nén, bấm "Cai dat PhotoTK.bat")
          + version.json (trong git) để app trên các máy biết có bản mới và tự cập nhật từ tag vX.Y.Z trên GitHub.
Bản dựng tạm nằm ở %LOCALAPPDATA%\\PhotoTK_build (ngoài Google Drive). Chạy: SETUP.bat  (--full: làm lại runtime)."""
import os, sys, shutil, subprocess, json, zipfile, tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # 1_Setup_Training
OUT = os.path.join(os.path.dirname(HERE), "TKUP_Photo_Share")
GUIDE_VIDEO = "HUONG_DAN_video.mp4"      # video hướng dẫn 2 phút nằm cạnh HUONG_DAN.txt — build KHÔNG được xóa
STAGE = os.path.join(os.environ.get("LOCALAPPDATA", tempfile.gettempdir()), "PhotoTK_build", "PhotoTK")
RT = os.path.join(STAGE, "runtime")
sys.path.insert(0, os.path.join(HERE, "src"))
SKIP = {"site-packages", "test", "tests", "idlelib", "ensurepip", "lib2to3", "turtledemo", "__pycache__", "venv"}

INSTALL_BAT = r"""@echo off
chcp 65001 >nul
title Cai dat PhotoTK
setlocal
set "SRC=%~dp0PhotoTK"
set "DST=%USERPROFILE%\PhotoTK"
echo ============================================
echo   CAI DAT PhotoTK v{ver}
echo   Thu muc cai: %DST%
echo ============================================
if not exist "%SRC%\runtime\python.exe" (
  echo.
  echo [LOI] Khong thay thu muc "PhotoTK" ben canh file nay.
  echo       Ban dang chay file tu BEN TRONG file zip. Hay:
  echo       1. Chuot phai vao file PhotoTK_Setup zip, chon "Extract All..." ^(Giai nen tat ca^)
  echo       2. Mo thu muc vua giai nen, bam dup lai "Cai dat PhotoTK.bat"
  echo.
  pause & exit /b 1
)
:waitclose
tasklist /fi "WINDOWTITLE eq PhotoTK v*" 2>nul | find /i "pythonw" >nul
if not errorlevel 1 (
  echo.
  echo [!] PhotoTK dang mo. Hay DONG cua so PhotoTK ^(cho no chay xong neu dang chinh anh^),
  echo     roi bam phim bat ky de cai tiep...
  pause >nul
  goto waitclose
)
echo [1/4] Chep chuong trinh ^(ban cu duoc thay hoan toan, cai dat va feedback cua ban duoc giu^)...
robocopy "%SRC%\runtime" "%DST%\runtime" /MIR /NFL /NDL /NJH /NJS /NP /R:2 /W:2 >nul
if %errorlevel% geq 8 goto copyfail
robocopy "%SRC%\app" "%DST%\app" /MIR /NFL /NDL /NJH /NJS /NP /R:2 /W:2 >nul
if %errorlevel% geq 8 goto copyfail
robocopy "%SRC%\models" "%DST%\models" /MIR /NFL /NDL /NJH /NJS /NP /R:2 /W:2 >nul
if %errorlevel% geq 8 goto copyfail
if exist "%DST%\config.json" (
  robocopy "%SRC%" "%DST%" /XF config.json /NFL /NDL /NJH /NJS /NP /R:2 /W:2 >nul
) else (
  robocopy "%SRC%" "%DST%" /NFL /NDL /NJH /NJS /NP /R:2 /W:2 >nul
)
if %errorlevel% geq 8 goto copyfail
echo [2/4] Go nhan "tai tu Internet" de Windows khong chan...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-ChildItem -LiteralPath (Join-Path $env:USERPROFILE 'PhotoTK') -Recurse -File | Unblock-File" >nul 2>&1
echo [3/4] Kiem tra chuong trinh chay duoc...
cd /d "%DST%\app"
"%DST%\runtime\python.exe" -E -s -X utf8 -c "import phototk, cv2, numpy, PIL.Image, comtypes, mediapipe; print('      OK - PhotoTK v' + phototk.VERSION)"
if errorlevel 1 (
  echo.
  echo [LOI] Chuong trinh khong chay duoc tren may nay. Chup man hinh nay gui cho nguoi phu trach.
  pause & exit /b 1
)
echo [4/4] Tao loi tat, kiem tra Photoshop va Google Drive...
"%DST%\runtime\python.exe" -E -s -X utf8 "%DST%\app\phototk\install.py"
echo.
echo ============================================
echo   CAI DAT XONG. Mo PhotoTK tu Desktop hoac Start Menu.
echo   Lan sau co ban moi: app tu bao va tu cap nhat.
echo ============================================
start "" /d "%DST%\app" "%DST%\runtime\pythonw.exe" -E -s -m phototk
pause
exit /b 0
:copyfail
echo.
echo [LOI] Khong chep duoc file ^(o dia day, hoac PhotoTK/thu muc dang bi mo^). Dong PhotoTK roi chay lai.
pause & exit /b 1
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
    for st in (sys.stdout, sys.stderr):                     # console Windows (cp1252) không in được tiếng Việt
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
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
    with open(os.path.join(OUT, "HUONG_DAN.txt"), "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(f"PhotoTK v{VERSION}\n\n"
                f"CÀI ĐẶT (máy mới hoặc cài đè bản cũ):\n"
                f"1. Tải file PhotoTK_Setup_v{VERSION}.zip về máy.\n"
                f"2. Chuột phải vào file zip > Extract All (Giải nén tất cả).\n"
                f"3. Mở thư mục vừa giải nén, bấm đúp 'Cai dat PhotoTK.bat'.\n"
                f"   (Windows hỏi 'Windows protected your PC' thì bấm More info > Run anyway.)\n"
                f"   App được cài vào thư mục người dùng\\PhotoTK, có lối tắt PhotoTK trên Desktop và Start Menu.\n"
                f"   Không cần quyền Admin, không cần cài Python. Cài đè giữ nguyên cài đặt cũ của bạn.\n"
                f"4. Máy cần Adobe Photoshop 2022 trở lên (để cân bằng màu). Muốn tự gửi link + mail thì cần\n"
                f"   Google Drive for Desktop và kết nối Google trong tab 'Google Drive & Gmail'.\n\n"
                f"CẬP NHẬT: khi có bản mới, app tự hiện thông báo lúc mở — bấm 'Yes' là app tự tải, tự cài, tự mở lại.\n"
                f"(Máy đang dùng bản 1.x: cài lại 1 lần bằng bộ cài này, từ đó về sau app tự cập nhật.)\n\n"
                f"GỠ CÀI ĐẶT: thư mục PhotoTK > 'Go cai dat PhotoTK.bat'.\n\n"
                f"CÁCH DÙNG: xem video {GUIDE_VIDEO} (khoảng 2 phút) trong cùng thư mục này.\n")
    # version.json (nằm trong git): app trên các máy đọc file này trên GitHub để biết có bản mới
    vj = os.path.join(HERE, "version.json")
    old = {}
    try:
        old = json.load(open(vj, encoding="utf-8"))
    except Exception:
        pass
    notes = ""
    for line in open(os.path.join(HERE, "CHANGELOG.md"), encoding="utf-8"):
        if line.startswith(f"## v{VERSION}"):
            notes = line[3:].strip()
            break
    from datetime import date
    with open(vj, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"version": VERSION, "date": date.today().strftime("%d-%m-%Y"), "notes": notes,
                   "setup_url": old.get("setup_url", "")}, f, ensure_ascii=False, indent=2)
        f.write("\n")
    # Dọn bản cũ (chỉ giữ bộ cài + gói cập nhật mới nhất). File đang bị app cũ dùng thì bỏ qua.
    keep = {os.path.basename(setup), "HUONG_DAN.txt", GUIDE_VIDEO, "desktop.ini"}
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
    print(f"Xong PhotoTK v{VERSION}: {setup} ({mb(setup)} MB). Phát hành: commit + tag v{VERSION} + push.")


if __name__ == "__main__":
    main()
