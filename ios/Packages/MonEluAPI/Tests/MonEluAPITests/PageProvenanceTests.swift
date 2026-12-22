import Foundation
import HTTPTypes
@testable import MonEluAPI
import MonEluCore
import OpenAPIRuntime
import Testing

private struct ReleaseStub: ClientTransport {
    let json: Data
    let release: String?

    func send(
        _ request: HTTPRequest,
        body: HTTPBody?,
        baseURL: URL,
        operationID: String
    ) async throws -> (HTTPResponse, HTTPBody?) {
        var response = HTTPResponse(status: .ok)
        response.headerFields[.contentType] = "application/json"
        if let release { response.headerFields[ReleaseMiddleware.header] = release }
        return (response, HTTPBody(json))
    }
}

private func fixture(_ name: String) throws -> Data {
    let url = try #require(Bundle.module.url(forResource: name, withExtension: "json", subdirectory: "Fixtures"))
    return try Data(contentsOf: url)
}

private final class Requests: @unchecked Sendable {
    private let lock = NSLock()
    private var urls: [URL] = []
    var all: [URL] { lock.withLock { urls } }
    func add(_ url: URL) { lock.withLock { urls.append(url) } }
}

private func temporaryFile() -> URL {
    FileManager.default.temporaryDirectory.appending(path: "origins-\(UUID().uuidString).json")
}

private let api = URL(string: "https://api.example.test")!
private let site = URL(string: "https://monelu.test/.well-known/monelu-origins.json")!

struct PageProvenanceTests {
    @Test func theReleaseHeaderReachesTheRecorderOfTheLoad() async throws {
        let client = MonEluAPI.client(baseURL: api, transport: ReleaseStub(json: try fixture("votes"), release: "42"))
        let recorder = ReleaseRecorder()
        try await ReleaseRecorder.$current.withValue(recorder) {
            _ = try await client.listVotes().ok.body.json
        }
        #expect(recorder.releaseIDs == ["42"])
    }

    @Test func aResponseWithoutTheHeaderRecordsNothing() async throws {
        let client = MonEluAPI.client(baseURL: api, transport: ReleaseStub(json: try fixture("votes"), release: nil))
        let recorder = ReleaseRecorder()
        try await ReleaseRecorder.$current.withValue(recorder) {
            _ = try await client.listVotes().ok.body.json
        }
        #expect(recorder.releaseIDs.isEmpty)
    }

    @Test func theOfflineTransportFailsAsOffline() async {
        let client = MonEluAPI.client(baseURL: api, transport: OfflineTransport())
        do {
            _ = try await client.listVotes()
            Issue.record("expected a failure")
        } catch {
            #expect(LoadFailure(error) == .offline)
        }
    }
}

struct FallbackDiscoveryTests {
    @Test func aFirstLaunchKnowsTheConfiguredFallbackWithoutAnyRequest() async {
        let requests = Requests()
        let discovery = FallbackDiscovery(
            apiOrigin: api, configuredOrigins: [URL(string: "https://read.monelu.test")!], documentURL: site,
            storeFile: temporaryFile(), fetch: { url in requests.add(url); throw URLError(.notConnectedToInternet) }
        )
        #expect(await discovery.origins == [URL(string: "https://read.monelu.test")!])
        #expect(requests.all.isEmpty)
    }

    @Test func theDocumentComesFromTheStaticSiteAndOutlivesTheProcess() async throws {
        let file = temporaryFile()
        let requests = Requests()
        let document = try JSONEncoder().encode(OriginDirectory(fallbackOrigins: [
            URL(string: "https://r2.monelu.test")!, URL(string: "http://plain.test")!,
        ]))
        let discovery = FallbackDiscovery(
            apiOrigin: api, configuredOrigins: [], documentURL: site, storeFile: file,
            fetch: { url in requests.add(url); return document }
        )
        #expect(await discovery.refresh())
        #expect(requests.all == [site])
        #expect(await discovery.origins == [URL(string: "https://r2.monelu.test")!])

        let relaunched = FallbackDiscovery(
            apiOrigin: api, configuredOrigins: [], documentURL: site, storeFile: file,
            fetch: { _ in throw URLError(.notConnectedToInternet) }
        )
        #expect(await relaunched.refresh() == false)
        #expect(await relaunched.origins == [URL(string: "https://r2.monelu.test")!])
    }

    @Test func aDocumentOnTheAPIHostIsNeverFetched() async {
        let requests = Requests()
        let discovery = FallbackDiscovery(
            apiOrigin: api, configuredOrigins: [], documentURL: URL(string: "https://api.example.test/origins.json")!,
            storeFile: temporaryFile(), fetch: { url in requests.add(url); return Data() }
        )
        #expect(await discovery.refresh() == false)
        #expect(requests.all.isEmpty)
    }

    @Test func theAPIOriginIsNeverItsOwnFallback() async {
        let discovery = FallbackDiscovery(
            apiOrigin: api, configuredOrigins: [api, URL(string: "https://read.monelu.test")!], documentURL: nil,
            storeFile: nil
        )
        #expect(await discovery.origins == [URL(string: "https://read.monelu.test")!])
    }

    @Test func theDocumentKeyIsFallbackOrigins() throws {
        let json = try JSONSerialization.jsonObject(
            with: JSONEncoder().encode(OriginDirectory(fallbackOrigins: [URL(string: "https://r2.monelu.test")!]))
        ) as? [String: [String]]
        #expect(json == ["fallback_origins": ["https://r2.monelu.test"]])
    }

    @Test func anUnreadableDocumentKeepsWhatWasKnown() async {
        let file = temporaryFile()
        let good = FallbackDiscovery(
            apiOrigin: api, configuredOrigins: [], documentURL: site, storeFile: file,
            fetch: { _ in try JSONEncoder().encode(OriginDirectory(fallbackOrigins: [URL(string: "https://r2.monelu.test")!])) }
        )
        await good.refresh()
        let broken = FallbackDiscovery(
            apiOrigin: api, configuredOrigins: [], documentURL: site, storeFile: file,
            fetch: { _ in Data("<html>".utf8) }
        )
        #expect(await broken.refresh() == false)
        #expect(await broken.origins == [URL(string: "https://r2.monelu.test")!])
    }
}
