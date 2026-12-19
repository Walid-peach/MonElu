import Foundation

public struct OriginDirectory: Codable, Equatable, Sendable {
    public let fallbackOrigins: [URL]

    public init(fallbackOrigins: [URL]) {
        self.fallbackOrigins = fallbackOrigins
    }

    enum CodingKeys: String, CodingKey {
        case fallbackOrigins = "fallback_origins"
    }
}

public actor FallbackDiscovery {
    public typealias Fetch = @Sendable (URL) async throws -> Data

    public let apiOrigin: URL
    public let configuredOrigins: [URL]
    public let documentURL: URL?
    private let storeFile: URL?
    private let fetch: Fetch
    private var discovered: [URL]

    public init(
        apiOrigin: URL,
        configuredOrigins: [URL],
        documentURL: URL?,
        storeFile: URL?,
        fetch: @escaping Fetch = FallbackDiscovery.download
    ) {
        self.apiOrigin = apiOrigin
        self.configuredOrigins = configuredOrigins
        self.documentURL = documentURL
        self.storeFile = storeFile
        self.fetch = fetch
        discovered = storeFile
            .flatMap { try? Data(contentsOf: $0) }
            .flatMap { try? JSONDecoder().decode(OriginDirectory.self, from: $0) }?
            .fallbackOrigins ?? []
    }

    public static func inApplicationSupport(
        apiOrigin: URL, configuredOrigins: [URL], documentURL: URL?
    ) -> FallbackDiscovery {
        let base = try? FileManager.default.url(
            for: .applicationSupportDirectory, in: .userDomainMask, appropriateFor: nil, create: true
        )
        let file = base?.appending(path: "MonElu/fallback-origins.json", directoryHint: .notDirectory)
        return FallbackDiscovery(
            apiOrigin: apiOrigin, configuredOrigins: configuredOrigins, documentURL: documentURL, storeFile: file
        )
    }

    public var origins: [URL] {
        var seen = Set<String>()
        return (discovered + configuredOrigins).filter { origin in
            guard isUsable(origin) else { return false }
            return seen.insert(origin.absoluteString).inserted
        }
    }

    @discardableResult
    public func refresh() async -> Bool {
        guard let documentURL, documentURL.scheme == "https", !sharesHost(documentURL, with: apiOrigin) else {
            return false
        }
        guard let data = try? await fetch(documentURL),
              let directory = try? JSONDecoder().decode(OriginDirectory.self, from: data)
        else { return false }
        let usable = directory.fallbackOrigins.filter(isUsable)
        discovered = usable
        persist(OriginDirectory(fallbackOrigins: usable))
        return true
    }

    private func isUsable(_ origin: URL) -> Bool {
        origin.scheme == "https" && origin.host() != nil && !sharesHost(origin, with: apiOrigin)
    }

    private func sharesHost(_ url: URL, with other: URL) -> Bool {
        url.host()?.lowercased() == other.host()?.lowercased()
    }

    private func persist(_ directory: OriginDirectory) {
        guard let storeFile, let data = try? JSONEncoder().encode(directory) else { return }
        try? FileManager.default.createDirectory(
            at: storeFile.deletingLastPathComponent(), withIntermediateDirectories: true
        )
        try? data.write(to: storeFile, options: [.atomic])
    }

    public static let download: Fetch = { url in
        let session = URLSession(configuration: .ephemeral)
        defer { session.finishTasksAndInvalidate() }
        let (data, response) = try await session.data(from: url)
        guard (response as? HTTPURLResponse)?.statusCode == 200 else { throw URLError(.badServerResponse) }
        return data
    }
}
