import Foundation
@testable import MonEluCore
import Testing

private struct Boom: Error {}

private struct Profile: Codable, Equatable, Sendable, PageSections {
    var name: String
    var votes: [Int]?

    var missingSections: [String] { votes == nil ? ["Votes récents"] : [] }
}

private struct NotCodable: Sendable {
    var name: String
}

private final class Clock: @unchecked Sendable {
    private let lock = NSLock()
    private var current: Date
    init(_ date: Date) { current = date }
    var now: Date { lock.withLock { current } }
    func advance(_ seconds: TimeInterval) { lock.withLock { current += seconds } }
}

private final class Fetches<Value: Sendable>: @unchecked Sendable {
    private let lock = NSLock()
    private var results: [Result<Value, any Error>]
    private var calls = 0
    init(_ results: [Result<Value, any Error>]) { self.results = results }
    var count: Int { lock.withLock { calls } }
    func next() throws -> Value {
        try lock.withLock {
            calls += 1
            return try results.removeFirst().get()
        }
    }
}

private actor Gate {
    private var opened = false
    private var waiters: [CheckedContinuation<Void, Never>] = []

    func wait() async {
        if opened { return }
        await withCheckedContinuation { waiters.append($0) }
    }

    func open() {
        opened = true
        waiters.forEach { $0.resume() }
        waiters.removeAll()
    }
}

private final class OrderedFetches: @unchecked Sendable {
    private let lock = NSLock()
    private var calls = 0
    let gate = Gate()
    var count: Int { lock.withLock { calls } }

    func next() async -> Profile {
        let call: Int = lock.withLock {
            calls += 1
            return calls
        }
        switch call {
        case 1: return Profile(name: "first", votes: [1])
        case 2:
            await gate.wait()
            return Profile(name: "A", votes: [2])
        default: return Profile(name: "B", votes: [3])
        }
    }

    func waitForCalls(_ expected: Int) async {
        for _ in 0..<1000 where count < expected {
            await Task.yield()
        }
    }
}

private func temporaryDirectory() -> URL {
    FileManager.default.temporaryDirectory.appending(path: "PageStoreTests-\(UUID().uuidString)", directoryHint: .isDirectory)
}

struct PageStoreTests {
    @Test func aSavedPageIsReadBackWithItsDateAndReleases() async {
        let store = PageStore(directory: temporaryDirectory())
        let date = Date(timeIntervalSince1970: 1_800_000_000)
        #expect(await store.save(Profile(name: "A", votes: [1]), for: "deputy:PA1", releaseIDs: ["r2", "r1"], at: date))
        let page = await store.page(for: "deputy:PA1", as: Profile.self)
        #expect(page?.value == Profile(name: "A", votes: [1]))
        #expect(page?.storedAt == date)
        #expect(page?.releaseIDs == ["r2", "r1"])
        #expect(await store.page(for: "deputy:PA2", as: Profile.self) == nil)
    }

    @Test func aPageSurvivesANewStoreOnTheSameDirectory() async {
        let directory = temporaryDirectory()
        await PageStore(directory: directory).save(Profile(name: "A", votes: []), for: "vote:1")
        let reopened = PageStore(directory: directory)
        #expect(await reopened.page(for: "vote:1", as: Profile.self)?.value.name == "A")
    }

    @Test func aValueThatIsNotCodableIsNeverStored() async {
        let store = PageStore(directory: temporaryDirectory())
        #expect(await store.save(NotCodable(name: "A"), for: "a") == false)
        #expect(await store.page(for: "a", as: NotCodable.self) == nil)
        #expect(PageStore.canStore(Profile.self))
        #expect(!PageStore.canStore(NotCodable.self))
    }

    @Test func aPageOfAnotherShapeIsAMissAndIsRemoved() async {
        let store = PageStore(directory: temporaryDirectory())
        await store.save(Profile(name: "A", votes: nil), for: "a")
        #expect(await store.page(for: "a", as: [Int].self) == nil)
        #expect(await store.count == 0)
    }

    @Test func aPageIsReadableForAtLeastSevenDays() async {
        let clock = Clock(Date(timeIntervalSince1970: 1_800_000_000))
        let store = PageStore(directory: temporaryDirectory(), now: { clock.now })
        await store.save(Profile(name: "A", votes: []), for: "a")
        clock.advance(PageStore.minimumRetention)
        await store.prune()
        #expect(await store.page(for: "a", as: Profile.self) != nil)
        clock.advance(PageStore.retention)
        #expect(await store.page(for: "a", as: Profile.self) == nil)
    }

    @Test func pruningPastCapacityKeepsEveryPageYoungerThanSevenDays() async {
        let clock = Clock(Date(timeIntervalSince1970: 1_800_000_000))
        let store = PageStore(directory: temporaryDirectory(), capacity: 1, now: { clock.now })
        await store.save(Profile(name: "old", votes: []), for: "old")
        clock.advance(PageStore.minimumRetention + 60)
        await store.save(Profile(name: "new", votes: []), for: "new")
        await store.save(Profile(name: "newer", votes: []), for: "newer")
        await store.prune()
        #expect(await store.count == 2)
        #expect(await store.page(for: "old", as: Profile.self) == nil)
    }

    @Test func anOlderPageNeverReplacesANewerOne() async {
        let store = PageStore(directory: temporaryDirectory())
        let newer = Date(timeIntervalSinceNow: -60)
        await store.save(Profile(name: "newer", votes: []), for: "a", at: newer)
        #expect(await store.save(Profile(name: "older", votes: []), for: "a", at: newer.addingTimeInterval(-1)) == false)
        #expect(await store.page(for: "a", as: Profile.self)?.value.name == "newer")
        #expect(await store.save(Profile(name: "later", votes: []), for: "a", at: newer.addingTimeInterval(1)))
        #expect(await store.page(for: "a", as: Profile.self)?.value.name == "later")
    }

    @Test func aPageDatedAfterNowDoesNotBlockWrites() async {
        let store = PageStore(directory: temporaryDirectory())
        await store.save(Profile(name: "future", votes: []), for: "a", at: Date(timeIntervalSinceNow: 2 * PageStore.clockTolerance))
        #expect(await store.save(Profile(name: "now", votes: []), for: "a"))
        #expect(await store.page(for: "a", as: Profile.self)?.value.name == "now")
    }

    @Test func theRecorderCollectsReleasesInsideItsTask() async {
        let recorder = ReleaseRecorder()
        await ReleaseRecorder.$current.withValue(recorder) {
            await withTaskGroup(of: Void.self) { group in
                group.addTask { ReleaseRecorder.current?.record("r2") }
                group.addTask { ReleaseRecorder.current?.record("r1") }
                group.addTask { ReleaseRecorder.current?.record("r1") }
            }
        }
        #expect(recorder.releaseIDs == ["r1", "r2"])
        #expect(ReleaseRecorder.current == nil)
    }
}

@MainActor
struct StoredLoaderTests {
    private func cache(_ store: PageStore) -> LoadCache {
        let cache = LoadCache()
        cache.pages = store
        return cache
    }

    private func loader(_ fetches: Fetches<Profile>, cache: LoadCache, key: String = "deputy:PA1") -> Loader<Profile> {
        Loader(cacheKey: key, cache: cache) { try fetches.next() }
    }

    @Test func aLoadedPageIsWrittenToTheStoreWithItsReleases() async {
        let store = PageStore(directory: temporaryDirectory())
        let fetches = Fetches<Profile>([.success(Profile(name: "A", votes: [1]))])
        let loader = Loader<Profile>(cacheKey: "deputy:PA1", cache: cache(store)) {
            ReleaseRecorder.current?.record("r7")
            return try fetches.next()
        }
        await loader.loadIfNeeded()
        #expect(loader.updatedAt != nil)
        #expect(loader.releaseIDs == ["r7"])
        let page = await store.page(for: "deputy:PA1", as: Profile.self)
        #expect(page?.value.name == "A")
        #expect(page?.releaseIDs == ["r7"])
        #expect(page?.storedAt == loader.updatedAt)
    }

    @Test func offlineAfterARelaunchItShowsTheStoredPageDatedWithTheFailure() async {
        let store = PageStore(directory: temporaryDirectory())
        let storedAt = Date(timeIntervalSinceNow: -3600)
        await store.save(Profile(name: "A", votes: [1]), for: "deputy:PA1", releaseIDs: ["r3"], at: storedAt)

        let fetches = Fetches<Profile>([.failure(URLError(.notConnectedToInternet))])
        let loader = loader(fetches, cache: cache(store))
        #expect(loader.state.isIdle)
        await loader.loadIfNeeded()
        #expect(loader.state.value == Profile(name: "A", votes: [1]))
        #expect(loader.refreshFailure == .offline)
        #expect(loader.updatedAt == storedAt)
        #expect(loader.releaseIDs == ["r3"])
        #expect(fetches.count == 1)
    }

    @Test func withNothingStoredOfflineIsStillTheOfflineState() async {
        let store = PageStore(directory: temporaryDirectory())
        let loader = loader(Fetches([.failure(URLError(.notConnectedToInternet))]), cache: cache(store))
        await loader.loadIfNeeded()
        #expect(loader.state.failure == .offline)
    }

    @Test func aStoredPageIsReplacedByAFreshCompleteOne() async {
        let store = PageStore(directory: temporaryDirectory())
        await store.save(Profile(name: "old", votes: [1]), for: "deputy:PA1", at: Date(timeIntervalSinceNow: -60))
        let loader = loader(Fetches([.success(Profile(name: "new", votes: [2]))]), cache: cache(store))
        await loader.loadIfNeeded()
        #expect(loader.state.value?.name == "new")
        #expect(loader.refreshFailure == nil)
        #expect(await store.page(for: "deputy:PA1", as: Profile.self)?.value.name == "new")
    }

    @Test func anIncompleteRefreshNeverReplacesACompletePage() async {
        let store = PageStore(directory: temporaryDirectory())
        let storedAt = Date(timeIntervalSinceNow: -60)
        await store.save(Profile(name: "complete", votes: [1]), for: "deputy:PA1", at: storedAt)
        let loader = loader(Fetches([.success(Profile(name: "partial", votes: nil))]), cache: cache(store))
        await loader.loadIfNeeded()
        #expect(loader.state.value == Profile(name: "complete", votes: [1]))
        #expect(loader.refreshFailure == .server)
        #expect(loader.updatedAt == storedAt)
        #expect(loader.missingSections.isEmpty)
        #expect(await store.page(for: "deputy:PA1", as: Profile.self)?.value.name == "complete")
    }

    @Test func anIncompletePageIsShownAndKeptWhenNothingCompleteExists() async {
        let store = PageStore(directory: temporaryDirectory())
        let loader = loader(Fetches([.success(Profile(name: "partial", votes: nil))]), cache: cache(store))
        await loader.loadIfNeeded()
        #expect(loader.state.value?.name == "partial")
        #expect(loader.missingSections == ["Votes récents"])
        #expect(await store.page(for: "deputy:PA1", as: Profile.self)?.value.name == "partial")
    }

    @Test func aCompleteRefreshReplacesAnIncompletePage() async {
        let store = PageStore(directory: temporaryDirectory())
        await store.save(Profile(name: "partial", votes: nil), for: "deputy:PA1")
        let loader = loader(Fetches([.success(Profile(name: "complete", votes: [1]))]), cache: cache(store))
        await loader.loadIfNeeded()
        #expect(loader.state.value?.name == "complete")
        #expect(loader.missingSections.isEmpty)
    }

    @Test func aDisabledCacheNeitherReadsNorWritesTheStore() async {
        let store = PageStore(directory: temporaryDirectory())
        await store.save(Profile(name: "stored", votes: [1]), for: "deputy:PA1")
        let cache = cache(store)
        cache.isEnabled = false
        let loader = loader(Fetches([.failure(Boom())]), cache: cache)
        await loader.loadIfNeeded()
        #expect(loader.state.failure == .server)
    }

    @Test func aLoaderWithoutAKeyNeverTouchesTheStore() async {
        let store = PageStore(directory: temporaryDirectory())
        let cache = cache(store)
        let loader = Loader<Profile>(cache: cache, key: { nil }) { _ in Profile(name: "A", votes: [1]) }
        await loader.loadIfNeeded()
        #expect(loader.state.value?.name == "A")
        #expect(await store.count == 0)
    }

    @Test func refreshesThatFinishOutOfOrderKeepTheNewest() async {
        let directory = temporaryDirectory()
        let cache = cache(PageStore(directory: directory))
        let fetches = OrderedFetches()
        let loader = Loader<Profile>(cacheKey: "deputy:PA1", cache: cache) { await fetches.next() }
        await loader.loadIfNeeded()
        #expect(loader.state.value?.name == "first")

        let refreshA = Task { await loader.refresh() }
        await fetches.waitForCalls(2)
        await loader.refresh()
        #expect(loader.state.value?.name == "B")
        let updatedAtB = loader.updatedAt

        await fetches.gate.open()
        await refreshA.value

        #expect(loader.state.value?.name == "B")
        #expect(loader.updatedAt == updatedAtB)
        #expect(loader.refreshFailure == nil)
        #expect(cache.value(for: "deputy:PA1", as: Profile.self)?.name == "B")
        let second = Loader<Profile>(cacheKey: "deputy:PA1", cache: cache) { Profile(name: "unused", votes: []) }
        #expect(second.state.value?.name == "B")
        let fresh = PageStore(directory: directory)
        let stored = await fresh.page(for: "deputy:PA1", as: Profile.self)
        #expect(stored?.value.name == "B")
        #expect(stored?.storedAt == updatedAtB)
    }

    @Test func aPageReopenedFromMemoryKeepsItsReleases() async {
        let store = PageStore(directory: temporaryDirectory())
        await store.save(Profile(name: "A", votes: [1]), for: "deputy:PA1", releaseIDs: ["r5"], at: Date(timeIntervalSinceNow: -60))
        let cache = cache(store)
        await loader(Fetches([.failure(URLError(.notConnectedToInternet))]), cache: cache).loadIfNeeded()

        let again = loader(Fetches([.failure(URLError(.notConnectedToInternet))]), cache: cache)
        #expect(again.releaseIDs == ["r5"])
        await again.loadIfNeeded()
        #expect(again.releaseIDs == ["r5"])
        #expect(cache.entry(for: "deputy:PA1", as: Profile.self)?.releaseIDs == ["r5"])
    }

    @Test func aPageOpenedAgainInTheSameLaunchKeepsItsStoredDate() async {
        let store = PageStore(directory: temporaryDirectory())
        let storedAt = Date(timeIntervalSinceNow: -7200)
        await store.save(Profile(name: "A", votes: [1]), for: "deputy:PA1", at: storedAt)
        let cache = cache(store)
        await loader(Fetches([.failure(URLError(.notConnectedToInternet))]), cache: cache).loadIfNeeded()

        let again = loader(Fetches([.failure(URLError(.notConnectedToInternet))]), cache: cache)
        #expect(again.updatedAt == storedAt)
        await again.loadIfNeeded()
        #expect(again.refreshFailure == .offline)
        #expect(again.updatedAt == storedAt)
    }
}
