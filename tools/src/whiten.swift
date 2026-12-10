import Foundation
import CoreImage
import ImageIO
import UniformTypeIdentifiers
// whiten <in> <out.jpg> <max width> [white point 0-255, default 242] [x0 x1 y0 y1: crop, fractions from the top left]
// Scales RGB so the light grey background (the white point) becomes pure white, then resizes and saves a JPEG.
let a = CommandLine.arguments
let inURL = URL(fileURLWithPath: a[1]), outURL = URL(fileURLWithPath: a[2])
let maxW = CGFloat(Double(a[3]) ?? 1920), wp = CGFloat(Double(a.count > 4 ? a[4] : "242") ?? 242)
guard let raw = CIImage(contentsOf: inURL) else { print("cannot read"); exit(1) }
// optional crop, as fractions of the picture from the top left: x0 x1 y0 y1
var box = raw.extent.insetBy(dx: 3, dy: 3)
if a.count > 8, let x0 = Double(a[5]), let x1 = Double(a[6]), let y0 = Double(a[7]), let y1 = Double(a[8]) {
  let W = raw.extent.width, H = raw.extent.height
  box = CGRect(x: floor(W * x0), y: floor(H * (1 - y1)), width: floor(W * (x1 - x0)), height: floor(H * (y1 - y0)))
}
let img = raw.cropped(to: box).transformed(by: CGAffineTransform(translationX: -box.minX, y: -box.minY))
let k = 255.0 / wp
let m = CIFilter(name: "CIColorMatrix")!
m.setValue(img, forKey: kCIInputImageKey)
m.setValue(CIVector(x: k, y: 0, z: 0, w: 0), forKey: "inputRVector")
m.setValue(CIVector(x: 0, y: k, z: 0, w: 0), forKey: "inputGVector")
m.setValue(CIVector(x: 0, y: 0, z: k, w: 0), forKey: "inputBVector")
var out = m.outputImage!.cropped(to: img.extent)
let clamp = CIFilter(name: "CIColorClamp")!
clamp.setValue(out, forKey: kCIInputImageKey)
out = clamp.outputImage!
let scale = min(1, maxW / img.extent.width)
if scale < 1 {
  // clamp first so Lanczos never samples outside the picture, then crop to whole pixels:
  // a fractional extent leaves a half-transparent edge row that the JPEG writer turns black
  let s = CIFilter(name: "CILanczosScaleTransform")!
  s.setValue(out.clampedToExtent(), forKey: kCIInputImageKey); s.setValue(scale, forKey: kCIInputScaleKey); s.setValue(1.0, forKey: kCIInputAspectRatioKey)
  out = s.outputImage!.cropped(to: CGRect(x: 0, y: 0, width: floor(img.extent.width * scale), height: floor(img.extent.height * scale)))
}
let ctx = CIContext(options: [.workingColorSpace: CGColorSpace(name: CGColorSpace.sRGB)!])
let cs = CGColorSpace(name: CGColorSpace.sRGB)!
try ctx.writeJPEGRepresentation(of: out, to: outURL, colorSpace: cs, options: [kCGImageDestinationLossyCompressionQuality as CIImageRepresentationOption: 0.84])
print("ok", outURL.lastPathComponent)
