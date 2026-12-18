"""SETUP: học gu màu + đóng gói/cập nhật thư mục 2_PhotoTK_App (portable, không cần cài Python).
Chạy: SETUP.bat  (thêm --full để làm lại runtime)."""
import os, sys, shutil, subprocess, json

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # 1_Setup_Training
APP = os.path.join(os.path.dirname(HERE), "2_PhotoTK_App")
RT = os.path.join(APP, "runtime")
sys.path.insert(0, os.path.join(HERE, "src"))
SKIP = {"site-packages", "test", "tests", "idlelib", "ensurepip", "lib2to3", "turtledemo", "__pycache__", "venv"}


def ignore(_, names):
    return [n for n in names if n in SKIP or n.endswith((".pyc", ".chm"))]


def build_runtime():
    py = os.path.dirname(sys.executable)
    print("Tạo runtime Python từ", py)
    shutil.rmtree(RT, ignore_errors=True)
    os.makedirs(RT)
    for f in os.listdir(py):   # python.exe, pythonw.exe (đã ký số) + DLL lõi
        if f.lower().endswith((".exe", ".dll")) and f.lower().startswith(("python", "vcruntime")):
            shutil.copy2(os.path.join(py, f), RT)
    for d in ("DLLs", "Lib", "tcl"):
        shutil.copytree(os.path.join(py, d), os.path.join(RT, d), ignore=ignore)


def install_libs():
    """Cài thư viện vào runtime khi requirements.txt thay đổi (so với dấu runtime/req.stamp)."""
    req = open(os.path.join(HERE, "requirements.txt"), encoding="utf-8").read()
    stamp = os.path.join(RT, "req.stamp")
    if os.path.exists(stamp) and open(stamp, encoding="utf-8").read() == req:
        return
    sp = os.path.join(RT, "Lib", "site-packages")
    print("Cài thư viện vào runtime...")
    # Cài ở thư mục tạm trên ổ máy rồi chép đè: xóa/ghi nhanh trong thư mục Google Drive dễ bị mất file
    import tempfile
    stage = tempfile.mkdtemp(prefix="phototk_libs_")
    pip = [sys.executable, "-m", "pip", "install", "-q", "--no-warn-script-location", "--target", stage]
    subprocess.check_call(pip + ["-r", os.path.join(HERE, "requirements.txt")])
    subprocess.check_call(pip + ["--no-deps", "mediapipe"])   # tránh kéo opencv-contrib/jax nặng
    shutil.copytree(stage, sp, dirs_exist_ok=True)
    shutil.rmtree(stage, ignore_errors=True)
    with open(stamp, "w", encoding="utf-8") as f:
        f.write(req)


def main():
    from phototk import VERSION, DEFAULTS
    from phototk.tune import learn_style
    print("Học gu màu từ ảnh mẫu...")
    print(learn_style(os.path.join(HERE, "Data_Training", "6 Preset_hình mẫu tham khảo")))
    if "--full" in sys.argv or not os.path.exists(os.path.join(RT, "pythonw.exe")):
        build_runtime()
    install_libs()
    shutil.copytree(os.path.join(HERE, "models"), os.path.join(APP, "models"), dirs_exist_ok=True)
    # Kiểm tra runtime: mọi thư viện phải import được
    subprocess.check_call([os.path.join(RT, "python.exe"), "-E", "-s", "-c",
                           "import PIL.Image, cv2, numpy, comtypes, mediapipe, googleapiclient.discovery, "
                           "google_auth_oauthlib.flow; print('Runtime OK, OpenCV', cv2.__version__)"])
    dst = os.path.join(APP, "app", "phototk")
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(os.path.join(HERE, "src", "phototk"), dst, ignore=ignore)
    shutil.copy2(os.path.join(HERE, "style.json"), APP)
    cfg = os.path.join(APP, "config.json")
    old = {}
    try:
        old = json.load(open(cfg, encoding="utf-8"))
    except Exception:
        pass
    if old.get("_version") != VERSION:   # version mới -> cấu hình mặc định mới (bản cũ lưu .bak)
        if old:
            shutil.copy2(cfg, cfg + ".bak")
        with open(cfg, "w", encoding="utf-8") as f:
            json.dump({"_version": VERSION, **DEFAULTS}, f, indent=2)
    with open(os.path.join(APP, "PhotoTK.bat"), "w", encoding="ascii", newline="\r\n") as f:
        f.write('@echo off\ncd /d "%~dp0app"\nstart "" "%~dp0runtime\\pythonw.exe" -E -s -m phototk\n')
    with open(os.path.join(APP, "HUONG_DAN.txt"), "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(f"PhotoTK v{VERSION}\n\n"
                "1. Bấm đúp PhotoTK.bat để mở app (không cần cài Python).\n"
                "2. Máy cần có Adobe Photoshop (2022 trở lên). App tự mở Photoshop khi chạy.\n"
                "   Gửi link Drive + Gmail: làm theo tab 'Google Drive & Gmail' (1 lần/máy).\n"
                "3. Chọn thư mục ảnh gốc, thư mục xuất (trong Google Drive), tên sự kiện, ngày -> RUN.\n"
                "4. Ảnh gốc không bị sửa. Báo cáo lọc ảnh: thư mục reports\\.\n"
                "5. Ghi góp ý ở tab Feedback.\n"
                "Mang sang máy khác: copy nguyên thư mục 2_PhotoTK_App.\n")
    with open(os.path.join(APP, "VERSION.txt"), "w") as f:
        f.write(VERSION)
    print(f"Xong: {APP} (PhotoTK v{VERSION})")


if __name__ == "__main__":
    main()
