import Foundation
@testable import MonEluUI
import MonEluCore
import Testing

struct StateViewTests {
    /// The website's MON-207 policy: nothing for 200 ms, then the placeholder;
    /// a screen without one keeps its spinner, shown at once (#697).
    @Test func loadingIndicatorWaitsBeforeThePlaceholder() {
        #expect(LoadingIndicator.revealDelay == .milliseconds(200))
        #expect(LoadingIndicator.shown(hasPlaceholder: true, delayElapsed: false) == .none)
        #expect(LoadingIndicator.shown(hasPlaceholder: true, delayElapsed: true) == .placeholder)
        #expect(LoadingIndicator.shown(hasPlaceholder: false, delayElapsed: false) == .spinner)
        #expect(LoadingIndicator.shown(hasPlaceholder: false, delayElapsed: true) == .spinner)
    }

    @Test func offlineAndServerFailuresReadDifferently() {
        let offline = FailureStateView.copy(for: .offline)
        let server = FailureStateView.copy(for: .server)
        #expect(offline != server)
        #expect(offline.title == "Pas de connexion")
        #expect(server.title == "Chargement impossible")
    }

    @MainActor @Test func aStoredPageNamesItsDateAndWhatIsMissing() {
        let date = Date(timeIntervalSince1970: 1_797_599_400)
        let banner = RefreshFailureBanner(failure: .offline, updatedAt: date, missingSections: ["bilan", "votes récents"])
        #expect(banner.failureText == "Hors connexion : page du \(MonEluFormat.moment(date)).")
        #expect(banner.missingText == "Indisponible pour l'instant : bilan, votes récents.")
        #expect(MonEluFormat.moment(date) == "18 déc. 2026 à 14 h 10")
        #expect(RefreshFailureBanner(failure: .server).failureText == "Mise à jour impossible : ces données peuvent dater.")
        #expect(RefreshFailureBanner(failure: nil).failureText == nil)
        #expect(RefreshFailureBanner.isShown(failure: nil, missingSections: ["bilan"]))
        #expect(!RefreshFailureBanner.isShown(failure: nil, missingSections: []))
    }
}

@MainActor
struct HemicycleChartTests {
    @Test func accessibilitySummaryCountsEachPosition() {
        let chart = HemicycleChart(deputies: [
            .init(id: "1", name: "A", group: "LFI", position: "contre"),
            .init(id: "2", name: "B", group: "EPR", position: "pour"),
            .init(id: "3", name: "C", group: "EPR", position: "pour"),
            .init(id: "4", name: "D", group: "RN", position: "nonVotant"),
        ])
        #expect(chart.summary == "2 pour, 1 contre, 1 non votant")
    }
}
