import AppKit
import PDFKit

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(1)
}

guard CommandLine.arguments.count == 4 else { fail("Usage: pdf-render file page output.png") }
let input = URL(fileURLWithPath: CommandLine.arguments[1])
guard let document = PDFDocument(url: input), !document.isLocked else { fail("PDF is unreadable or password protected") }
guard let number = Int(CommandLine.arguments[2]), number > 0, number <= document.pageCount,
      let page = document.page(at: number - 1) else { fail("PDF page is out of range") }
let output = URL(fileURLWithPath: CommandLine.arguments[3])
let bounds = page.bounds(for: .cropBox)
guard bounds.width > 0, bounds.height > 0 else { fail("Invalid PDF page dimensions") }
let scale = min(2.0, 2000.0 / max(bounds.width, bounds.height))
let width = max(1, Int(bounds.width * scale)), height = max(1, Int(bounds.height * scale))
if !FileManager.default.fileExists(atPath: output.path) {
    let thumbnail = page.thumbnail(of: NSSize(width: width, height: height), for: .cropBox)
    guard let tiff = thumbnail.tiffRepresentation,
          let bitmap = NSBitmapImageRep(data: tiff),
          let png = bitmap.representation(using: .png, properties: [:]) else { fail("Cannot render PDF page") }
    do { try png.write(to: output, options: .atomic) } catch { fail(error.localizedDescription) }
}
let result: [String: Any] = ["image": output.path, "width": width, "height": height,
                            "page": number, "pages": document.pageCount]
let data = try JSONSerialization.data(withJSONObject: result, options: [.sortedKeys])
print(String(data: data, encoding: .utf8)!)
