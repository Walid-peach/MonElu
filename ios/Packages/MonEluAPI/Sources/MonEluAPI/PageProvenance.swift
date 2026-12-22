import Foundation
import HTTPTypes
import MonEluCore
import OpenAPIRuntime

public struct ReleaseMiddleware: ClientMiddleware {
    public static let header = HTTPField.Name("X-MonElu-Release")!

    public init() {}

    public func intercept(
        _ request: HTTPRequest,
        body: HTTPBody?,
        baseURL: URL,
        operationID: String,
        next: (HTTPRequest, HTTPBody?, URL) async throws -> (HTTPResponse, HTTPBody?)
    ) async throws -> (HTTPResponse, HTTPBody?) {
        let (response, responseBody) = try await next(request, body, baseURL)
        if let release = response.headerFields[Self.header], !release.isEmpty {
            ReleaseRecorder.current?.record(release)
        }
        return (response, responseBody)
    }
}

#if DEBUG
public struct OfflineTransport: ClientTransport {
    public init() {}

    public func send(
        _ request: HTTPRequest,
        body: HTTPBody?,
        baseURL: URL,
        operationID: String
    ) async throws -> (HTTPResponse, HTTPBody?) {
        throw URLError(.notConnectedToInternet)
    }
}
#endif
