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
    print("Cài thư viện vào runtime...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "--no-warn-script-location", "--target",
                           os.path.join(RT, "Lib", "site-packages"), "-r", os.path.join(HERE, "requirements.txt")])


def main():
    from phototk import VERSION, DEFAULTS
    from phototk.tune import learn_style
    print("Học gu màu từ ảnh mẫu...")
    print(learn_style(os.path.join(HERE, "Data_Training", "6 Preset_hình mẫu tham khảo")))
    if "--full" in sys.argv or not os.path.exists(os.path.join(RT, "pythonw.exe")):
        build_runtime()
    dst = os.path.join(APP, "app", "phototk")
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(os.path.join(HERE, "src", "phototk"), dst, ignore=ignore)
    shutil.copy2(os.path.join(HERE, "style.json"), APP)
    cfg = os.path.join(APP, "config.json")
    if not os.path.exists(cfg):   # không ghi đè cấu hình người dùng đã sửa
        with open(cfg, "w", encoding="utf-8") as f:
            json.dump(DEFAULTS, f, indent=2)
    with open(os.path.join(APP, "PhotoTK.bat"), "w", encoding="ascii", newline="\r\n") as f:
        f.write('@echo off\ncd /d "%~dp0app"\nstart "" "%~dp0runtime\\pythonw.exe" -E -s -m phototk\n')
    with open(os.path.join(APP, "HUONG_DAN.txt"), "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(f"PhotoTK v{VERSION}\n\n"
                "1. Bấm đúp PhotoTK.bat để mở app (không cần cài Python).\n"
                "2. Máy cần có Adobe Photoshop (2022 trở lên). App tự mở Photoshop khi chạy.\n"
                "3. Chọn thư mục ảnh gốc, thư mục xuất (trong Google Drive), tên sự kiện, ngày -> RUN.\n"
                "4. Ảnh gốc không bị sửa. Báo cáo lọc ảnh: thư mục reports\\.\n"
                "5. Ghi góp ý ở tab Feedback.\n"
                "Mang sang máy khác: copy nguyên thư mục 2_PhotoTK_App.\n")
    with open(os.path.join(APP, "VERSION.txt"), "w") as f:
        f.write(VERSION)
    print(f"Xong: {APP} (PhotoTK v{VERSION})")


if __name__ == "__main__":
    main()
