import Foundation
import MonEluCore
@testable import MonEluFeatures
import Testing

private func temporaryStore() -> PageStore {
    PageStore(directory: FileManager.default.temporaryDirectory.appending(path: "FeaturesPageStore-\(UUID().uuidString)"))
}

struct PageStoreFeatureTests {
    @Test func everyStoredCivicPageCanBeKept() {
        #expect(PageStore.canStore(VoteDetail.self))
        #expect(PageStore.canStore(DeputyProfilePage.self))
        #expect(PageStore.canStore(DissidentVotes.self))
        #expect(PageStore.canStore(ComparePage.self))
        #expect(PageStore.canStore(AgendaWeek.self))
        #expect(PageStore.canStore(ElectionPage.self))
        #expect(PageStore.canStore(DeputyReview.self))
        #expect(PageStore.canStore(FeedScreen.self))
        #expect(PageStore.canStore([VoteItem].self))
        #expect(PageStore.canStore([DeputyItem].self))
        #expect(PageStore.canStore(LoiList.self))
        #expect(PageStore.canStore(LoiAmendements.self))
        #expect(PageStore.canStore(LoiPage?.self))
        #expect(PageStore.canStore(ThemePage?.self))
        #expect(PageStore.canStore(DepartmentPage?.self))
        #expect(PageStore.canStore(GroupPage?.self))
        #expect(PageStore.canStore(ExploreHub.self))
    }

    @Test func chatAndLocationAnswersAreNeverKept() {
        #expect(!PageStore.canStore(ChatAnswer.self))
        #expect(!PageStore.canStore(QuizResult.self))
    }

    @Test func aRecordedVoteRoundTripsThroughTheStore() async throws {
        let vote = try await LiveVotesService(client: stubClient(try fixture("vote_detail"))).vote(id: "VTANR5L17V8434")
        let store = temporaryStore()
        #expect(await store.save(vote, for: "vote:VTANR5L17V8434", releaseIDs: ["12"]))
        let page = try #require(await store.page(for: "vote:VTANR5L17V8434", as: VoteDetail.self))
        #expect(page.value == vote)
        #expect(page.releaseIDs == ["12"])
    }

    @Test func aRecordedProfileRoundTripsAndIsComplete() async throws {
        let profile = try await LiveDeputiesServiceTests.service().profilePage(id: "PA1008")
        #expect(profile.missingSections.isEmpty)
        let store = temporaryStore()
        await store.save(profile, for: "deputy:PA1008")
        #expect(await store.page(for: "deputy:PA1008", as: DeputyProfilePage.self)?.value == profile)
    }

    @Test func aProfileNamesTheSectionsThatFailed() async throws {
        var profile = try await LiveDeputiesServiceTests.service().profilePage(id: "PA1008")
        profile.scorecard = nil
        profile.recentVotes = nil
        #expect(profile.missingSections == ["l'activité en séance", "les votes récents"])
    }

    @Test func theFeedNamesAMissingRecapOnlyWhereOneWasAsked() throws {
        let page = FeedPage.placeholder
        #expect(FeedScreen(page: page, week: nil, expectsWeek: true).missingSections == ["le récapitulatif de la semaine"])
        #expect(FeedScreen(page: page, week: nil, expectsWeek: false).missingSections.isEmpty)
    }
}
