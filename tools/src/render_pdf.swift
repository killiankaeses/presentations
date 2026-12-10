// Render every page of a PDF to PNG: render_pdf <in.pdf> <outdir> [scale]
import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers
let a = CommandLine.arguments
let scale = a.count > 3 ? Double(a[3])! : 1.0
guard let doc = CGPDFDocument(URL(fileURLWithPath: a[1]) as CFURL) else { print("cannot open"); exit(1) }
for i in 1...doc.numberOfPages {
  let page = doc.page(at: i)!
  let box = page.getBoxRect(.mediaBox)
  let w = Int(box.width * scale), h = Int(box.height * scale)
  let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
                      space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
  ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1)); ctx.fill(CGRect(x: 0, y: 0, width: w, height: h))
  ctx.scaleBy(x: scale, y: scale); ctx.drawPDFPage(page)
  let out = URL(fileURLWithPath: a[2] + "/p" + String(format: "%02d", i) + ".png")
  let d = CGImageDestinationCreateWithURL(out as CFURL, UTType.png.identifier as CFString, 1, nil)!
  CGImageDestinationAddImage(d, ctx.makeImage()!, nil); CGImageDestinationFinalize(d)
}
print("pages:", doc.numberOfPages, "size:", doc.page(at: 1)!.getBoxRect(.mediaBox).size)
