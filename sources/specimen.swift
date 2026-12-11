// swift spec.swift <out.png> <mode: weights|compare> <fontdir> <notopath>
import CoreText; import CoreGraphics; import Foundation; import ImageIO; import UniformTypeIdentifiers
let a = CommandLine.arguments
let out = a[1], mode = a[2], dir = a[3], noto = a[4]
func font(_ p: String, _ s: CGFloat) -> CTFont {
  let d = CTFontManagerCreateFontDescriptorsFromURL(URL(fileURLWithPath: p) as CFURL) as! [CTFontDescriptor]
  return CTFontCreateWithFontDescriptor(d[0], s, nil) }
func ui(_ s: CGFloat, bold: Bool = false) -> CTFont { CTFontCreateWithName((bold ? "Helvetica-Bold" : "Helvetica") as CFString, s, nil) }
let ink = CGColor(red: 0.08, green: 0.09, blue: 0.12, alpha: 1), grey = CGColor(red: 0.45, green: 0.47, blue: 0.52, alpha: 1)
let accent = CGColor(red: 0.12, green: 0.42, blue: 0.36, alpha: 1)
func draw(_ ctx: CGContext, _ t: String, _ f: CTFont, _ x: CGFloat, _ y: CGFloat, _ c: CGColor) {
  let s = NSAttributedString(string: t, attributes: [NSAttributedString.Key(kCTFontAttributeName as String): f,
      NSAttributedString.Key(kCTForegroundColorAttributeName as String): c])
  ctx.textPosition = CGPoint(x: x, y: y); CTLineDraw(CTLineCreateWithAttributedString(s), ctx) }
var W = 1600, H = 900
var rows: [(String, String)] = []
if mode == "weights" { H = 1000 } else { H = 1040 }
let ctx = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
ctx.setFillColor(CGColor(red: 0.985, green: 0.98, blue: 0.965, alpha: 1)); ctx.fill(CGRect(x: 0, y: 0, width: W, height: H))
let Hf = CGFloat(H)
if mode == "weights" {
  draw(ctx, "Sunda Pasangan", ui(56, bold: true), 80, Hf - 120, ink)
  draw(ctx, "Aksara Sunda dengan pasangan utuh  ·  Sundanese script with full pasangan", ui(28), 80, Hf - 170, grey)
  let ws = [("Regular", "400"), ("Medium", "500"), ("SemiBold", "600"), ("Bold", "700")]
  let text = "ᮃᮊ᮫ᮞᮛ ᮞᮥᮔ᮫ᮓ ᮘᮔ᮫ᮓᮥᮀ"
  for (i, (n, w)) in ws.enumerated() {
    let y = Hf - 330 - CGFloat(i) * 175
    ctx.setStrokeColor(CGColor(red: 0.86, green: 0.85, blue: 0.82, alpha: 1)); ctx.setLineWidth(2)
    ctx.stroke(CGRect(x: 80, y: y - 70, width: CGFloat(W) - 160, height: 0))
    draw(ctx, "\(n) \(w)", ui(26), 80, y + 10, grey)
    draw(ctx, text, font("\(dir)/SundaPasangan-\(n).ttf", 96), 400, y, ink)
  }
} else {
  draw(ctx, "Noto Sans Sundanese", ui(30, bold: true), 360, Hf - 110, grey)
  draw(ctx, "Sunda Pasangan", ui(30, bold: true), 1000, Hf - 110, accent)
  let words = [("ᮞᮥᮔ᮫ᮓ", "sunda"), ("ᮃᮊ᮫ᮞᮛ", "aksara"), ("ᮙᮔ᮫ᮒᮛᮤ", "mantri"), ("ᮕᮔ᮫ᮏᮀ", "panjang"), ("ᮊᮛ᮫ᮚ", "karya")]
  let fn = font(noto, 96), fp = font("\(dir)/SundaPasangan-Regular.ttf", 96)
  for (i, (t, l)) in words.enumerated() {
    let y = Hf - 270 - CGFloat(i) * 175
    ctx.setStrokeColor(CGColor(red: 0.86, green: 0.85, blue: 0.82, alpha: 1)); ctx.setLineWidth(2)
    ctx.stroke(CGRect(x: 80, y: y - 75, width: CGFloat(W) - 160, height: 0))
    draw(ctx, l, ui(30), 80, y + 10, grey)
    draw(ctx, t, fn, 360, y, ink)
    draw(ctx, t, fp, 1000, y, ink)
  }
}
let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: out) as CFURL, UTType.png.identifier as CFString, 1, nil)!
CGImageDestinationAddImage(d, ctx.makeImage()!, nil); CGImageDestinationFinalize(d)
