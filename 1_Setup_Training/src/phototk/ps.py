"""Điều khiển Adobe Photoshop qua COM (comtypes, thuần Python) + script JSX."""
import json, time

JSX = r"""
var P = %s;
app.displayDialogs = DialogModes.NO;
app.preferences.rulerUnits = Units.PIXELS;
var doc = app.open(new File(P.src));
var out = "ok";
try {
  if (doc.mode != DocumentMode.RGB) doc.changeMode(ChangeMode.RGB);
  if (doc.bitsPerChannel != BitsPerChannelType.EIGHT) doc.bitsPerChannel = BitsPerChannelType.EIGHT;
  // nhiều lớp hoặc PNG nền trong suốt -> gộp lớp (phần trong suốt thành nền trắng)
  if (doc.layers.length > 1 || !doc.activeLayer.isBackgroundLayer) doc.flatten();
  var W = doc.width.as("px"), H = doc.height.as("px");
  var k = 1;
  if (P.angle) {
    doc.rotateCanvas(P.angle);
    var t = Math.abs(P.angle) * Math.PI / 180;
    k = 1 / (Math.cos(t) + Math.max(W / H, H / W) * Math.sin(t));
  }
  var W2 = doc.width.as("px"), H2 = doc.height.as("px");
  if (P.crop) {
    var cx = (P.crop[0] + P.crop[2]) / 2 * W - W / 2 + W2 / 2;
    var cy = (P.crop[1] + P.crop[3]) / 2 * H - H / 2 + H2 / 2;
    var cw = (P.crop[2] - P.crop[0]) * W * k, ch = (P.crop[3] - P.crop[1]) * H * k;
    if (P.ra) {   // tỉ lệ chuẩn a:b -> khung pixel nguyên a*n x b*n: đúng tỉ lệ tuyệt đối, không kéo dãn
      var n = Math.max(1, Math.floor(Math.min(cw / P.ra, ch / P.rb) + 1e-6));
      cw = P.ra * n; ch = P.rb * n;
    } else { cw = Math.round(cw); ch = Math.round(ch); }
    var x0 = Math.round(Math.max(0, Math.min(cx - cw / 2, W2 - cw))), y0 = Math.round(Math.max(0, Math.min(cy - ch / 2, H2 - ch)));
    if (x0 != 0 || y0 != 0 || cw != W2 || ch != H2) doc.crop([x0, y0, x0 + cw, y0 + ch]);
  }
  var w = doc.width.as("px"), h = doc.height.as("px"), s = P.long ? P.long / Math.max(w, h) : 1;
  // thu nhỏ (nếu người dùng chọn): MỘT hệ số cho cả hai chiều; mặc định giữ nguyên pixel gốc
  if (s < 1) doc.resizeImage(UnitValue(Math.round(w * s), "px"), UnitValue(Math.round(h * s), "px"), 72, ResampleMethod.BICUBICSHARPER);
  var d = new ActionDescriptor(), A = P.acr;
  d.putString(charIDToTypeID("CMod"), "Filter");
  d.putEnumerated(charIDToTypeID("Sett"), charIDToTypeID("Sett"), charIDToTypeID("Cst "));
  d.putEnumerated(charIDToTypeID("WBal"), charIDToTypeID("WBal"), charIDToTypeID("Cst "));
  d.putInteger(charIDToTypeID("Temp"), A.Temp);
  d.putInteger(charIDToTypeID("Tint"), A.Tint);
  d.putDouble(charIDToTypeID("Ex12"), A.Ex12);
  d.putInteger(charIDToTypeID("Cr12"), A.Cr12);
  d.putInteger(charIDToTypeID("Hi12"), A.Hi12);
  d.putInteger(charIDToTypeID("Sh12"), A.Sh12);
  d.putInteger(charIDToTypeID("Wh12"), A.Wh12 || 0);
  d.putInteger(charIDToTypeID("Bk12"), A.Bk12 || 0);
  d.putInteger(charIDToTypeID("Cl12"), A.Cl12);
  d.putInteger(charIDToTypeID("Vibr"), A.Vibr);
  d.putInteger(charIDToTypeID("Strt"), 0);
  d.putInteger(charIDToTypeID("Shrp"), A.Shrp);
  d.putInteger(charIDToTypeID("LNR "), A.LNR);
  d.putInteger(charIDToTypeID("CNR "), A.CNR || 25);
  executeAction(stringIDToTypeID("Adobe Camera Raw Filter"), d, DialogModes.NO);
  out = "ok " + doc.width.as("px") + "x" + doc.height.as("px");
  try { doc.convertProfile("sRGB IEC61966-2.1", Intent.RELATIVECOLORIMETRIC, true, false); } catch (e) {}
  var o = new TiffSaveOptions();
  o.imageCompression = TIFFEncoding.NONE; o.embedColorProfile = true; o.layers = false;
  doc.saveAs(new File(P.dst), o, true);
} catch (e) { out = "ERR " + e; }
doc.close(SaveOptions.DONOTSAVECHANGES);
if (P.purge) { try { app.purge(PurgeTarget.ALLCACHES); } catch (e) {} }
out;
"""


class Photoshop:
    def __init__(self):
        self.app = None
        self.count = 0

    def connect(self, tries=4, wait=8):
        """Kết nối (tự mở Photoshop nếu chưa mở). Photoshop khởi động nguội mất 15-40 giây và Windows trả
        "Server execution failed" trong lúc đó -> thử lại vài lần thay vì bỏ cuộc (trước đây: âm thầm không chỉnh màu)."""
        import comtypes.client as cc
        err = None
        for i in range(tries):
            try:
                self.app = cc.CreateObject("Photoshop.Application", dynamic=True)
                self.app.DisplayDialogs = 3   # không hiện hộp thoại
                return self.app.Version
            except Exception as e:
                err, self.app = e, None
                time.sleep(wait)
        raise RuntimeError(f"không mở được Photoshop sau {tries} lần thử: {err}")

    def js(self, code):
        if self.app is None:
            self.connect()
        return str(self.app.DoJavaScript(code))

    def edit(self, src, dst, angle, crop, acr, long_edge, ratio=None):
        """Mở ảnh -> xoay thẳng -> crop đúng tỉ lệ `ratio` (a, b) -> (thu nhỏ nếu long_edge > 0) -> Camera Raw -> TIFF.
        Trả về chuỗi "ok WxH"."""
        self.count += 1
        p = {"src": src.replace("\\", "/"), "dst": dst.replace("\\", "/"), "angle": -angle,
             "crop": crop, "acr": acr, "long": int(long_edge or 0), "purge": self.count % 25 == 0,
             "ra": ratio[0] if ratio else 0, "rb": ratio[1] if ratio else 0}
        code = JSX % json.dumps(p)
        for attempt in range(2):     # Photoshop lỗi/treo -> kết nối lại 1 lần
            try:
                res = self.js(code)
                if res.startswith("ERR"):
                    raise RuntimeError(res)
                return res
            except Exception:
                if attempt:
                    raise
                self.app = None
                time.sleep(3)
