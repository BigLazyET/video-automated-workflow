// Local visual index for story.py. Run with swift index.swift <media folder> ...
import AppKit
import AVFoundation
import Vision
import CryptoKit

let output = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
    .appendingPathComponent("output/library_" + UUID().uuidString.prefix(8))
let images: Set = ["png", "jpg", "jpeg"]
let types = images.union(["mov", "mp4", "m4v"])
typealias Record = [String: Any]

func inspect(_ image: CGImage, _ name: String) throws -> Record {
    let bitmap = NSBitmapImageRep(cgImage: image)
    guard let jpeg = bitmap.representation(using: .jpeg, properties: [.compressionFactor: 0.8]) else {
        throw Failure("不能生成缩略图")
    }
    try jpeg.write(to: output.appendingPathComponent(name))
    var pixels = [UInt8](repeating: 0, count: 32 * 32)
    pixels.withUnsafeMutableBytes { data in
        let ctx = CGContext(data: data.baseAddress, width: 32, height: 32, bitsPerComponent: 8,
                            bytesPerRow: 32, space: CGColorSpaceCreateDeviceGray(), bitmapInfo: 0)
        ctx?.draw(image, in: CGRect(x: 0, y: 0, width: 32, height: 32))
    }
    let ordered = pixels.sorted()
    let contrast = Int(ordered[1003]) - Int(ordered[20])
    let request = VNClassifyImageRequest()
    try VNImageRequestHandler(cgImage: image).perform([request])
    var labels: [String: Double] = [:]
    for tag in (request.results ?? []).prefix(18) where tag.confidence >= 0.05 {
        labels[tag.identifier] = (Double(tag.confidence) * 1000).rounded() / 1000
    }
    return ["thumbnail": name, "contrast": contrast, "labels": labels]
}

struct Failure: Error, CustomStringConvertible {
    let description: String
    init(_ reason: String) { description = reason }
}

func fingerprint(_ url: URL) throws -> String {
    let file = try FileHandle(forReadingFrom: url)
    defer { try? file.close() }
    var hash = SHA256()
    while let chunk = try file.read(upToCount: 1024 * 1024), !chunk.isEmpty { hash.update(data: chunk) }
    return hash.finalize().map { String(format: "%02x", $0) }.joined()
}

func conform(_ url: URL, id: String) throws -> URL {
    guard let ffmpeg = ProcessInfo.processInfo.environment["FFMPEG"], ffmpeg.hasPrefix("/") else {
        throw Failure("需要恒定 24 fps，设置 FFMPEG 为可执行文件绝对路径可自动转码")
    }
    let path = output.appendingPathComponent(id + ".mp4")
    let job = Process()
    job.executableURL = URL(fileURLWithPath: ffmpeg)
    job.arguments = ["-nostdin", "-v", "error", "-n", "-i", url.path, "-map", "0:v:0",
                     "-an", "-vf", "fps=24", "-c:v", "libx264",
                     "-pix_fmt", "yuv420p", "-crf", "17", path.path]
    try job.run()
    job.waitUntilExit()
    guard job.terminationStatus == 0 else { throw Failure("工作副本转码失败") }
    return path
}

func index(_ url: URL, id: String, converted: Bool = false) async throws -> Record {
    var row: Record = ["id": id, "path": url.path]
    if images.contains(url.pathExtension.lowercased()) {
        guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
              let image = CGImageSourceCreateThumbnailAtIndex(source, 0, [
                  kCGImageSourceCreateThumbnailFromImageAlways: true,
                  kCGImageSourceCreateThumbnailWithTransform: true,
                  kCGImageSourceThumbnailMaxPixelSize: 480] as CFDictionary) else {
            throw Failure("图片无法解码")
        }
        row["kind"] = "image"
        row["samples"] = [try inspect(image, id + ".jpg")]
    } else {
        let asset = AVURLAsset(url: url)
        guard let track = try await asset.loadTracks(withMediaType: .video).first else {
            throw Failure("缺少视频轨")
        }
        let (fps, minTime, range) = try await track.load(.nominalFrameRate, .minFrameDuration, .timeRange)
        guard abs(fps - 24) < 0.001, abs(minTime.seconds * 24 - 1) < 0.001 else {
            guard !converted else { throw Failure("工作副本帧率异常") }
            let copy = try conform(url, id: id)
            var result = try await index(copy, id: id, converted: true)
            guard let count = result["frames"] as? Int,
                  abs(Double(count) - range.duration.seconds * 24) <= 1 else {
                throw Failure("工作副本时长偏差超过一帧")
            }
            result["original"] = url.path
            result["working_sha256"] = try fingerprint(copy)
            return result
        }
        let frames = Int((range.duration.seconds * 24).rounded(.down))
        guard frames > 0 else { throw Failure("空视频") }
        let generator = AVAssetImageGenerator(asset: asset)
        generator.appliesPreferredTrackTransform = true
        generator.maximumSize = CGSize(width: 480, height: 480)
        generator.requestedTimeToleranceBefore = .zero
        generator.requestedTimeToleranceAfter = .zero
        var samples = [Record]()
        for frame in stride(from: 0, to: frames, by: 12) {
            let time = range.start + CMTime(value: Int64(frame), timescale: 24)
            let (image, _) = try await generator.image(at: time)
            var sample = try inspect(image, "\(id)-\(frame).jpg")
            sample["frame"] = frame
            samples.append(sample)
        }
        row["kind"] = "video"
        row["frames"] = frames
        row["samples"] = samples
    }
    return row
}

func sources() throws -> [URL] {
    guard CommandLine.arguments.count > 1 else { throw Failure("用法 swift davinci/index.swift 素材目录 …") }
    var files = [URL]()
    for path in CommandLine.arguments.dropFirst() {
        let dir = URL(fileURLWithPath: path).standardizedFileURL
        guard let items = FileManager.default.enumerator(at: dir, includingPropertiesForKeys: [.isRegularFileKey],
                                        options: [.skipsHiddenFiles, .skipsPackageDescendants]) else {
            throw Failure("无法打开 \(path)")
        }
        for case let file as URL in items where types.contains(file.pathExtension.lowercased()) {
            if try file.resourceValues(forKeys: [.isRegularFileKey]).isRegularFile == true { files.append(file) }
        }
    }
    guard !files.isEmpty else { throw Failure("未找到 PNG、JPEG、MP4、MOV 或 M4V") }
    return files
}

func scan() async throws {
    let files = try sources()
    try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
    var assets = [Record](), rejected = [Record]()
    var seen = Set<String>()
    for file in files.sorted(by: { $0.path < $1.path }) {
        do {
            let id = try fingerprint(file)
            guard seen.insert(id).inserted else { throw Failure("内容重复") }
            var asset = try await index(file, id: String(id.prefix(16)))
            asset["sha256"] = id
            assets.append(asset)
        } catch {
            rejected.append(["path": file.path, "reason": String(describing: error)])
            FileHandle.standardError.write(Data("跳过 \(file.lastPathComponent) \(error)\n".utf8))
        }
    }
    let path = output.appendingPathComponent("index.json")
    try JSONSerialization.data(withJSONObject: ["assets": assets, "rejected": rejected],
                               options: [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]).write(to: path)
    print(path.path)
    if assets.isEmpty { throw Failure("没有可用素材，请检查索引中的拒绝原因") }
}

do { try await scan() } catch {
    FileHandle.standardError.write(Data("\(error)\n".utf8))
    exit(1)
}
