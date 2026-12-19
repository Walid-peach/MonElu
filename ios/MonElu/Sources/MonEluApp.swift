import MonEluAPI
import MonEluCore
import MonEluFeatures
import MonEluUI
import SwiftUI

@main
struct MonEluApp: App {
    private let configService: AppConfigService
    private let services: AppServices

    init() {
        Typography.registerFonts()
        NavigationBarStyle.apply()
        MonEluAPI.configureURLCache()
        #if DEBUG
        // `MonEluNoLoadCache`, passed at launch, turns the in-memory page cache
        // off, to measure a page switch with and without it.
        if ProcessInfo.processInfo.arguments.contains(where: { $0.hasSuffix("MonEluNoLoadCache") }) {
            LoadCache.shared.isEnabled = false
        }
        #endif
        let store = try? PageStore.inApplicationSupport()
        LoadCache.shared.pages = store
        let discovery = FallbackDiscovery.inApplicationSupport(
            apiOrigin: AppEnvironment.apiBaseURL,
            configuredOrigins: AppEnvironment.fallbackOrigins,
            documentURL: AppEnvironment.originDiscoveryURL
        )
        Task.detached(priority: .utility) {
            await store?.prune()
            await discovery.refresh()
        }
        let client = Self.client()
        configService = AppConfigService(client: client)
        services = AppServices(client: client)
    }

    private static func client() -> Client {
        #if DEBUG
        if ProcessInfo.processInfo.arguments.contains(where: { $0.hasSuffix("MonEluOffline") }) {
            return MonEluAPI.client(baseURL: AppEnvironment.apiBaseURL, transport: OfflineTransport())
        }
        #endif
        return MonEluAPI.client(baseURL: AppEnvironment.apiBaseURL)
    }

    var body: some Scene {
        WindowGroup {
            LaunchGate(service: configService, services: services, appVersion: AppEnvironment.appVersion)
        }
    }
}
