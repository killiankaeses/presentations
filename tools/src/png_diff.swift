// png_diff <dirA> <dirB>: per page, the share of pixels that differ by more than 24 levels, and their bounding box
import Foundation
import CoreGraphics
import ImageIO
func load(_ p: String) -> (Int, Int, [UInt8])? {
  guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: p) as CFURL, nil),
        let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else { return nil }
  let w = img.width, h = img.height
  var buf = [UInt8](repeating: 0, count: w * h * 4)
  let ctx = CGContext(data: &buf, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                      space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
  ctx.draw(img, in: CGRect(x: 0, y: 0, width: w, height: h))
  return (w, h, buf)
}
let a = CommandLine.arguments
let files = try! FileManager.default.contentsOfDirectory(atPath: a[1]).filter { $0.hasSuffix(".png") }.sorted()
for f in files {
  guard let A = load(a[1] + "/" + f), let B = load(a[2] + "/" + f) else { print(f, "missing"); continue }
  if A.0 != B.0 || A.1 != B.1 { print(f, "size differs"); continue }
  var n = 0, x0 = Int.max, y0 = Int.max, x1 = -1, y1 = -1
  for y in 0..<A.1 { for x in 0..<A.0 {
    let i = (y * A.0 + x) * 4
    let d = max(abs(Int(A.2[i]) - Int(B.2[i])), abs(Int(A.2[i+1]) - Int(B.2[i+1])), abs(Int(A.2[i+2]) - Int(B.2[i+2])))
    if d > 24 { n += 1; x0 = min(x0, x); y0 = min(y0, y); x1 = max(x1, x); y1 = max(y1, y) }
  } }
  let pct = Double(n) * 100 / Double(A.0 * A.1)
  print(f, String(format: "%.2f%%", pct), n > 0 ? "box \(x0),\(y0)-\(x1),\(y1)" : "")
}
