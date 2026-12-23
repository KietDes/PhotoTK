"""Nhận diện khuôn mặt (OpenCV YuNet) + biểu cảm (MediaPipe Face Landmarker). Offline, miễn phí."""
import os
import numpy as np, cv2

from . import ROOT

MODELS = os.path.join(ROOT, "models")
_m = {}


def _yunet():
    if "yn" not in _m:
        _m["yn"] = cv2.FaceDetectorYN.create(os.path.join(MODELS, "face_detection_yunet_2023mar.onnx"),
                                             "", (320, 320), 0.75, 0.3, 5000)
    return _m["yn"]


def _landmarker():
    if "lm" not in _m:
        try:
            import mediapipe as mp
            from mediapipe.tasks.python import vision, BaseOptions
            from mediapipe.tasks.python.vision import FaceLandmarksConnections as C
            ids = lambda cs: sorted({c.start for c in cs} | {c.end for c in cs})
            _m["sets"] = {"oval": ids(C.FACE_LANDMARKS_FACE_OVAL), "lips": ids(C.FACE_LANDMARKS_LIPS),
                          "leye": ids(C.FACE_LANDMARKS_LEFT_EYE), "reye": ids(C.FACE_LANDMARKS_RIGHT_EYE),
                          "lbrow": ids(C.FACE_LANDMARKS_LEFT_EYEBROW), "rbrow": ids(C.FACE_LANDMARKS_RIGHT_EYEBROW)}
            opt = vision.FaceLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=os.path.join(MODELS, "face_landmarker.task")),
                output_face_blendshapes=True, num_faces=1)
            det = vision.FaceLandmarker.create_from_options(opt)
            import atexit
            atexit.register(det.close)   # đóng gọn khi thoát (tránh lỗi rác khi tắt)
            _m["lm"] = (mp, det)
        except Exception:
            _m["lm"] = None   # không có MediaPipe -> bỏ qua phần biểu cảm
    return _m["lm"]


def detect(rgb, min_rel=0.012, max_side=2560, full=False):
    """Trả về danh sách mặt [x, y, w, h, score] (pixel), lớn -> nhỏ. Bỏ mặt quá nhỏ (< min_rel * cạnh ngang)."""
    h, w = rgb.shape[:2]
    yn = _yunet()
    s = 1.0
    if max(w, h) > max_side:   # ảnh đủ pixel (26-60MP): dò trên bản thu nhỏ rồi quy đổi tọa độ -> nhanh và ổn định hơn
        s = max_side / max(w, h)
        small = cv2.resize(rgb, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
        yn.setInputSize((small.shape[1], small.shape[0]))
        _, res = yn.detect(cv2.cvtColor(small, cv2.COLOR_RGB2BGR))
    else:
        yn.setInputSize((w, h))
        _, res = yn.detect(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    if res is None and max(w, h) > 800:
        # mặt rất to (ảnh cận chân dung) YuNet hay bỏ sót ở độ phân giải gốc -> dò lại trên ảnh thu nhỏ
        s = 640 / max(w, h)
        small = cv2.resize(rgb, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
        yn.setInputSize((small.shape[1], small.shape[0]))
        _, res = yn.detect(cv2.cvtColor(small, cv2.COLOR_RGB2BGR))
    if res is None:
        return []
    # hướng mặt (yaw): mũi lệch khỏi điểm giữa hai mắt, tính theo khoảng cách hai mắt.
    # > 0 = mặt quay về phía PHẢI ảnh, < 0 = quay về phía TRÁI ảnh, ~0 = nhìn thẳng.
    faces = [[float(r[0]) / s, float(r[1]) / s, float(r[2]) / s, float(r[3]) / s, float(r[14]),
              float((r[8] - (r[4] + r[6]) / 2) / max(abs(r[6] - r[4]), 1e-3))]
             for r in res if r[2] / s >= min_rel * w]
    faces = sorted(faces, key=lambda f: -f[2] * f[3])
    return faces if full else [f[:5] for f in faces]


def _run(rgb, face):
    """Chạy Face Landmarker trên vùng quanh 1 mặt. Trả về (kết quả, x0, y0, tỉ lệ phóng) hoặc None."""
    lm = _landmarker()
    if not lm:
        return None
    mp, det = lm
    x, y, fw, fh = face[:4]
    m = 0.45 * fw
    H, W = rgb.shape[:2]
    x0, y0, x1, y1 = int(max(0, x - m)), int(max(0, y - m)), int(min(W, x + fw + m)), int(min(H, y + fh + m))
    crop = np.ascontiguousarray(rgb[y0:y1, x0:x1])
    if crop.shape[0] < 32 or crop.shape[1] < 32:
        return None
    cw, ch = crop.shape[1], crop.shape[0]
    if max(crop.shape[:2]) < 192:   # phóng to mặt nhỏ để MediaPipe đọc tốt hơn
        s = 192 / max(crop.shape[:2])
        crop = cv2.resize(crop, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=crop))
    return (r, x0, y0, cw, ch) if r.face_landmarks else None


def expression(rgb, face):
    """Điểm biểu cảm 0..1: blink (nhắm mắt), jaw (há miệng), smile (cười). None nếu không đo được."""
    o = _run(rgb, face)
    if not o or not o[0].face_blendshapes:
        return None
    b = {c.category_name: c.score for c in o[0].face_blendshapes[0]}
    return {"blink": (b["eyeBlinkLeft"] + b["eyeBlinkRight"]) / 2,
            "jaw": b["jawOpen"],
            "smile": (b["mouthSmileLeft"] + b["mouthSmileRight"]) / 2}


def mesh(rgb, face):
    """478 điểm mốc khuôn mặt (pixel trên ảnh) hoặc None."""
    o = _run(rgb, face)
    if not o:
        return None
    r, x0, y0, cw, ch = o
    return np.array([[x0 + p.x * cw, y0 + p.y * ch] for p in r.face_landmarks[0]], np.float32)


def sets():
    _landmarker()
    return _m.get("sets", {})


def skin_mask(rgb, box):
    """Mặt nạ da (0/255) trong vùng box [x0,y0,x1,y1] theo dải màu YCrCb."""
    x0, y0, x1, y1 = box
    ycc = cv2.cvtColor(rgb[y0:y1, x0:x1], cv2.COLOR_RGB2YCrCb)
    m = cv2.inRange(ycc, (40, 133, 77), (255, 175, 130))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    return cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)
