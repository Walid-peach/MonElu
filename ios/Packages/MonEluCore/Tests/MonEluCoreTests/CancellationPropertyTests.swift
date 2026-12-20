import Foundation
@testable import MonEluCore
import Testing

private struct Layer: WrapsUnderlyingError {
    let underlyingError: any Error
}

private struct Boom: Error {}

enum LoadFailureRoot: CaseIterable, Sendable {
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
    nonisolated static let cases: [(LoadFailureRoot, Int, Bool)] = LoadFailureRoot.allCases.flatMap { root in
        (0...3).flatMap { depth in [false, true].map { (root, depth, $0) } }
    }

    @Test(arguments: cases)
    func aCancelledLoadNeverShowsAFailure(root: LoadFailureRoot, depth: Int, loadedFirst: Bool) async {
        let error = (0..<depth).reduce(root.error) { inner, _ in Layer(underlyingError: inner) }
        let content = [3, 1, 4]

        let outcomes = Outcomes(loadedFirst ? [.success(content), .failure(error)] : [.failure(error)])
        let loader = Loader<[Int]>(isEmpty: { $0.isEmpty }, fetch: { try outcomes.next() })
        if loadedFirst { await loader.load() }
        await loader.load()

        if root.isCancellation {
            #expect(loader.state.failure == nil)
            if loadedFirst {
                #expect(loader.state.value == content)
            } else {
                #expect(loader.state.isIdle)
            }
        } else {
            #expect(loader.state.failure != nil)
        }
    }
}
