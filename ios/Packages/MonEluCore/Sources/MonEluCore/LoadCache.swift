import Foundation

/// What screens loaded during this launch, kept in memory so a page opened
/// again shows at once instead of starting from a spinner.
///
/// A `Loader` given a key reads its last value here when it is created, shows
/// it, and fetches again behind it; the fresh answer replaces what is on screen
/// and what is stored. The app attaches a `PageStore` as `pages`, the disk
/// tier a `Loader` reads when this one misses, so an opened page survives a
/// relaunch offline (ADR-054 §1); a cache built by a test has none.
///
/// Keys name the page and what it was asked for (`deputy:PA1008`,
/// `votes:<criteria>`), so two screens never read each other's value; a value
/// of another type under the same key is a miss.
@MainActor
public final class LoadCache {
    /// The app's cache. Tests build their own, so they never share values.
    public static let shared = LoadCache()

    /// The most pages kept; the one read or written longest ago goes first.
    public let capacity: Int
    /// False makes every read a miss and drops every write, so a run can be
    /// measured without the cache.
    public var isEnabled = true
    public var pages: PageStore?

    private struct Entry {
        var value: any Sendable
        var updatedAt: Date
        var releaseIDs: [String]
        var lastUsed: UInt64
    }

    private var entries: [String: Entry] = [:]
    private var clock: UInt64 = 0
    private static var lastFetchStart = Date.distantPast

    public static func fetchStart(now: Date = Date()) -> Date {
        lastFetchStart = max(now, lastFetchStart.addingTimeInterval(0.000_001))
        return lastFetchStart
    }

    public init(capacity: Int = 200) {
        self.capacity = max(1, capacity)
    }

    public var count: Int { entries.count }

    public var persistentStore: PageStore? {
        isEnabled ? pages : nil
    }

    public func value<Value: Sendable>(for key: String, as type: Value.Type = Value.self) -> Value? {
        entry(for: key, as: type)?.value
    }

    public func entry<Value: Sendable>(
        for key: String, as type: Value.Type = Value.self
    ) -> (value: Value, updatedAt: Date, releaseIDs: [String])? {
        guard isEnabled, let entry = entries[key], let value = entry.value as? Value else { return nil }
        entries[key]?.lastUsed = tick()
        return (value, entry.updatedAt, entry.releaseIDs)
    }

    @discardableResult
    public func store<Value: Sendable>(
        _ value: Value, for key: String, updatedAt: Date = Date(), releaseIDs: [String] = []
    ) -> Bool {
        guard isEnabled else { return false }
        if let existing = entries[key], existing.updatedAt > updatedAt, existing.updatedAt <= Date().addingTimeInterval(PageStore.clockTolerance) {
            return false
        }
        entries[key] = Entry(value: value, updatedAt: updatedAt, releaseIDs: releaseIDs, lastUsed: tick())
        while entries.count > capacity, let oldest = entries.min(by: { $0.value.lastUsed < $1.value.lastUsed }) {
            entries[oldest.key] = nil
        }
        return true
    }

    public func removeAll() {
        entries.removeAll()
    }

    private func tick() -> UInt64 {
        clock += 1
        return clock
    }
}
