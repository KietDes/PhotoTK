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
    var x0 = Math.max(0, Math.min(cx - cw / 2, W2 - cw)), y0 = Math.max(0, Math.min(cy - ch / 2, H2 - ch));
    doc.crop([x0, y0, x0 + cw, y0 + ch]);
  }
  var w = doc.width.as("px"), h = doc.height.as("px"), s = P.long / Math.max(w, h);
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
  try { doc.convertProfile("sRGB IEC61966-2.1", Intent.RELATIVECOLORIMETRIC, true, false); } catch (e) {}
  var o = new TiffSaveOptions();
  o.imageCompression = TIFFEncoding.NONE; o.embedColorProfile = true; o.layers = false;
  doc.saveAs(new File(P.dst), o, true);
} catch (e) { out = "ERR " + e; }
doc.close(SaveOptions.DONOTSAVECHANGES);
out;
"""


class Photoshop:
    def __init__(self):
        self.app = None

    def connect(self):
        import comtypes.client as cc
        self.app = cc.CreateObject("Photoshop.Application", dynamic=True)
        self.app.DisplayDialogs = 3   # không hiện hộp thoại
        return self.app.Version

    def js(self, code):
        if self.app is None:
            self.connect()
        return str(self.app.DoJavaScript(code))

    def edit(self, src, dst, angle, crop, acr, long_edge):
        p = {"src": src.replace("\\", "/"), "dst": dst.replace("\\", "/"), "angle": -angle,
             "crop": crop, "acr": acr, "long": long_edge}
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
