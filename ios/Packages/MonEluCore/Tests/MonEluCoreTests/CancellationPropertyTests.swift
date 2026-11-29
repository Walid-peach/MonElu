import Foundation
@testable import MonEluCore
import Testing

private struct SeededGenerator: RandomNumberGenerator {
    var state: UInt64

    init(seed: Int) { state = UInt64(seed) &+ 0x9E37_79B9_7F4A_7C15 }

    mutating func next() -> UInt64 {
        state &+= 0x9E37_79B9_7F4A_7C15
        var z = state
        z = (z ^ (z >> 30)) &* 0xBF58_476D_1CE4_E5B9
        z = (z ^ (z >> 27)) &* 0x94D0_49BB_1331_11EB
        return z ^ (z >> 31)
    }
}

private struct Layer: WrapsUnderlyingError {
    let underlyingError: any Error
}

private struct Boom: Error {}

private enum Root: CaseIterable {
    case cancellation, urlCancelled, offline, badResponse, other

    var error: any Error {
        switch self {
        case .cancellation: CancellationError()
        case .urlCancelled: URLError(.cancelled)
        case .offline: URLError(.notConnectedToInternet)
        case .badResponse: URLError(.badServerResponse)
        case .other: Boom()
        }
    }

    var isCancellation: Bool { self == .cancellation || self == .urlCancelled }
}

private final class Outcomes: @unchecked Sendable {
    private let lock = NSLock()
    private var results: [Result<[Int], any Error>]
    init(_ results: [Result<[Int], any Error>]) { self.results = results }
    func next() throws -> [Int] { try lock.withLock { try results.removeFirst().get() } }
}

@MainActor
struct CancellationPropertyTests {
    @Test(arguments: 0..<200)
    func aCancelledLoadNeverShowsAFailure(seed: Int) async {
        var rng = SeededGenerator(seed: seed)
        let root = Root.allCases.randomElement(using: &rng)!
        let depth = Int.random(in: 0...3, using: &rng)
        let error = (0..<depth).reduce(root.error) { inner, _ in Layer(underlyingError: inner) }
        let loadedFirst = Bool.random(using: &rng)
        let content = (0..<Int.random(in: 1...4, using: &rng)).map { _ in Int.random(in: 0...99, using: &rng) }

        let outcomes = Outcomes(loadedFirst ? [.success(content), .failure(error)] : [.failure(error)])
        let loader = Loader<[Int]>(isEmpty: { $0.isEmpty }, fetch: { try outcomes.next() })
        if loadedFirst { await loader.load() }
        await loader.load()

        if root.isCancellation {
            #expect(loader.state.failure == nil, "seed \(seed): \(root) under \(depth) layers")
            if loadedFirst {
                #expect(loader.state.value == content, "seed \(seed)")
            } else {
                #expect(loader.state.isIdle, "seed \(seed)")
            }
        } else {
            #expect(loader.state.failure != nil, "seed \(seed): \(root) under \(depth) layers")
        }
    }
}
