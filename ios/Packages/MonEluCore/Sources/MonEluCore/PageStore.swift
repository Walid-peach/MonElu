import CryptoKit
import Foundation

public struct StoredPage<Value: Sendable>: Sendable {
    public let value: Value
    public let storedAt: Date
    public let releaseIDs: [String]

    public init(value: Value, storedAt: Date, releaseIDs: [String]) {
        self.value = value
        self.storedAt = storedAt
        self.releaseIDs = releaseIDs
    }
}

public protocol PageSections {
    var missingSections: [String] { get }
}

public actor PageStore {
    public static let minimumRetention: TimeInterval = 7 * 24 * 3600
    public static let retention: TimeInterval = 30 * 24 * 3600
    public static let clockTolerance: TimeInterval = 300

    public let directory: URL
    public let capacity: Int
    private let now: @Sendable () -> Date

    public init(directory: URL, capacity: Int = 1000, now: @escaping @Sendable () -> Date = { Date() }) {
        self.directory = directory
        self.capacity = max(1, capacity)
        self.now = now
    }

    public static func inApplicationSupport() throws -> PageStore {
        let base = try FileManager.default.url(
            for: .applicationSupportDirectory, in: .userDomainMask, appropriateFor: nil, create: true
        )
        var directory = base.appending(path: "MonElu/Pages", directoryHint: .isDirectory)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try directory.setResourceValues(values)
        return PageStore(directory: directory)
    }

    public static func canStore<Value>(_ type: Value.Type) -> Bool {
        type is any Codable.Type
    }

    public var count: Int {
        files().count
    }

    public func page<Value: Sendable>(for key: String, as type: Value.Type = Value.self) -> StoredPage<Value>? {
        guard let codable = Value.self as? any Codable.Type else { return nil }
        let file = file(for: key)
        guard let data = try? Data(contentsOf: file) else { return nil }
        guard let page = try? Self.decode(codable, from: data),
              page.key == key,
              let value = page.value as? Value
        else {
            try? FileManager.default.removeItem(at: file)
            return nil
        }
        guard now().timeIntervalSince(page.storedAt) <= Self.retention else {
            try? FileManager.default.removeItem(at: file)
            return nil
        }
        return StoredPage(value: value, storedAt: page.storedAt, releaseIDs: page.releaseIDs)
    }

    @discardableResult
    public func save<Value: Sendable>(
        _ value: Value, for key: String, releaseIDs: [String] = [], at storedAt: Date? = nil
    ) -> Bool {
        guard let codable = value as? any Codable else { return false }
        let date = storedAt ?? now()
        let file = file(for: key)
        if let data = try? Data(contentsOf: file),
           let existing = try? JSONDecoder().decode(Stamp.self, from: data),
           existing.storedAt > date, existing.storedAt <= now().addingTimeInterval(Self.clockTolerance) {
            return false
        }
        do {
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            let data = try Self.encode(codable, key: key, storedAt: date, releaseIDs: releaseIDs)
            try data.write(to: file, options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication])
            return true
        } catch {
            return false
        }
    }

    public func remove(_ key: String) {
        try? FileManager.default.removeItem(at: file(for: key))
    }

    public func removeAll() {
        for file in files() {
            try? FileManager.default.removeItem(at: file)
        }
    }

    public func prune() {
        let current = now()
        var kept: [(url: URL, date: Date)] = []
        for file in files() {
            guard let data = try? Data(contentsOf: file),
                  let stamp = try? JSONDecoder().decode(Stamp.self, from: data),
                  current.timeIntervalSince(stamp.storedAt) <= Self.retention
            else {
                try? FileManager.default.removeItem(at: file)
                continue
            }
            kept.append((file, stamp.storedAt))
        }
        guard kept.count > capacity else { return }
        let removable = kept
            .filter { current.timeIntervalSince($0.date) > Self.minimumRetention }
            .sorted { $0.date < $1.date }
        for file in removable.prefix(kept.count - capacity) {
            try? FileManager.default.removeItem(at: file.url)
        }
    }

    private func file(for key: String) -> URL {
        let digest = SHA256.hash(data: Data(key.utf8)).map { String(format: "%02x", $0) }.joined()
        return directory.appending(path: "\(digest).json", directoryHint: .notDirectory)
    }

    private func files() -> [URL] {
        let urls = (try? FileManager.default.contentsOfDirectory(
            at: directory, includingPropertiesForKeys: nil, options: [.skipsHiddenFiles]
        )) ?? []
        return urls.filter { $0.pathExtension == "json" }
    }

    private struct Stamp: Decodable {
        let storedAt: Date
    }

    private struct Envelope<Value: Codable>: Codable {
        let key: String
        let storedAt: Date
        let releaseIDs: [String]
        let value: Value
    }

    private struct Decoded {
        let key: String
        let storedAt: Date
        let releaseIDs: [String]
        let value: Any
    }

    private static func encode<Value: Codable>(
        _ value: Value, key: String, storedAt: Date, releaseIDs: [String]
    ) throws -> Data {
        try JSONEncoder().encode(Envelope(key: key, storedAt: storedAt, releaseIDs: releaseIDs, value: value))
    }

    private static func decode<Value: Codable>(_ type: Value.Type, from data: Data) throws -> Decoded {
        let envelope = try JSONDecoder().decode(Envelope<Value>.self, from: data)
        return Decoded(
            key: envelope.key, storedAt: envelope.storedAt, releaseIDs: envelope.releaseIDs, value: envelope.value
        )
    }
}

public final class ReleaseRecorder: Sendable {
    @TaskLocal public static var current: ReleaseRecorder?

    private let ids = Locked<Set<String>>([])

    public init() {}

    public func record(_ id: String) {
        _ = ids.withLock { $0.insert(id) }
    }

    public var releaseIDs: [String] {
        ids.withLock { $0.sorted() }
    }
}

final class Locked<State>: @unchecked Sendable {
    private let lock = NSLock()
    private var state: State

    init(_ state: State) {
        self.state = state
    }

    func withLock<Result>(_ body: (inout State) -> Result) -> Result {
        lock.lock()
        defer { lock.unlock() }
        return body(&state)
    }
}
