@_spi(Generated) public import OpenAPIRuntime
#if os(Linux)
@preconcurrency public import struct Foundation.URL
@preconcurrency public import struct Foundation.Data
@preconcurrency public import struct Foundation.Date
#else
public import struct Foundation.URL
public import struct Foundation.Data
public import struct Foundation.Date
#endif
public protocol APIProtocol: Sendable {
    func listDeputies(_ input: Operations.ListDeputies.Input) async throws -> Operations.ListDeputies.Output
    func getDeputyStats(_ input: Operations.GetDeputyStats.Input) async throws -> Operations.GetDeputyStats.Output
    func listScorecards(_ input: Operations.ListScorecards.Input) async throws -> Operations.ListScorecards.Output
    func exportScorecardsCsv(_ input: Operations.ExportScorecardsCsv.Input) async throws -> Operations.ExportScorecardsCsv.Output
    func getDeputy(_ input: Operations.GetDeputy.Input) async throws -> Operations.GetDeputy.Output
    func getDeputyVotes(_ input: Operations.GetDeputyVotes.Input) async throws -> Operations.GetDeputyVotes.Output
    func exportDeputyVotesCsv(_ input: Operations.ExportDeputyVotesCsv.Input) async throws -> Operations.ExportDeputyVotesCsv.Output
    func getScorecard(_ input: Operations.GetScorecard.Input) async throws -> Operations.GetScorecard.Output
    func getAlignment(_ input: Operations.GetAlignment.Input) async throws -> Operations.GetAlignment.Output
    func getDissidentVotes(_ input: Operations.GetDissidentVotes.Input) async throws -> Operations.GetDissidentVotes.Output
    func getDivergingVotes(_ input: Operations.GetDivergingVotes.Input) async throws -> Operations.GetDivergingVotes.Output
    func getDepartment(_ input: Operations.GetDepartment.Input) async throws -> Operations.GetDepartment.Output
    func locateCirconscription(_ input: Operations.LocateCirconscription.Input) async throws -> Operations.LocateCirconscription.Output
    func listAbroadCirconscriptions(_ input: Operations.ListAbroadCirconscriptions.Input) async throws -> Operations.ListAbroadCirconscriptions.Output
    func listGroups(_ input: Operations.ListGroups.Input) async throws -> Operations.ListGroups.Output
    func getGroup(_ input: Operations.GetGroup.Input) async throws -> Operations.GetGroup.Output
    func getTheme(_ input: Operations.GetTheme.Input) async throws -> Operations.GetTheme.Output
    func getQuestions(_ input: Operations.GetQuestions.Input) async throws -> Operations.GetQuestions.Output
    func getWeekly(_ input: Operations.GetWeekly.Input) async throws -> Operations.GetWeekly.Output
    func match(_ input: Operations.Match.Input) async throws -> Operations.Match.Output
    func shareResult(_ input: Operations.ShareResult.Input) async throws -> Operations.ShareResult.Output
    func getQuizShare(_ input: Operations.GetQuizShare.Input) async throws -> Operations.GetQuizShare.Output
    func listVotes(_ input: Operations.ListVotes.Input) async throws -> Operations.ListVotes.Output
    func latestVotes(_ input: Operations.LatestVotes.Input) async throws -> Operations.LatestVotes.Output
    func exportVotePositionsCsv(_ input: Operations.ExportVotePositionsCsv.Input) async throws -> Operations.ExportVotePositionsCsv.Output
    func getVote(_ input: Operations.GetVote.Input) async throws -> Operations.GetVote.Output
    func listLois(_ input: Operations.ListLois.Input) async throws -> Operations.ListLois.Output
    func getLoi(_ input: Operations.GetLoi.Input) async throws -> Operations.GetLoi.Output
    func listLoiAmendements(_ input: Operations.ListLoiAmendements.Input) async throws -> Operations.ListLoiAmendements.Output
    func search(_ input: Operations.Search.Input) async throws -> Operations.Search.Output
    func shareAnswer(_ input: Operations.ShareAnswer.Input) async throws -> Operations.ShareAnswer.Output
    func getChatShare(_ input: Operations.GetChatShare.Input) async throws -> Operations.GetChatShare.Output
    func verify(_ input: Operations.Verify.Input) async throws -> Operations.Verify.Output
    func getVerification(_ input: Operations.GetVerification.Input) async throws -> Operations.GetVerification.Output
    func getKeyUsage(_ input: Operations.GetKeyUsage.Input) async throws -> Operations.GetKeyUsage.Output
    func submitChatFeedback(_ input: Operations.SubmitChatFeedback.Input) async throws -> Operations.SubmitChatFeedback.Output
    func submitErrorReport(_ input: Operations.SubmitErrorReport.Input) async throws -> Operations.SubmitErrorReport.Output
    func recordInstallEvent(_ input: Operations.RecordInstallEvent.Input) async throws -> Operations.RecordInstallEvent.Output
    func getAgenda(_ input: Operations.GetAgenda.Input) async throws -> Operations.GetAgenda.Output
    func getFeed(_ input: Operations.GetFeed.Input) async throws -> Operations.GetFeed.Output
    func getFeedWeek(_ input: Operations.GetFeedWeek.Input) async throws -> Operations.GetFeedWeek.Output
    func getElection2027(_ input: Operations.GetElection2027.Input) async throws -> Operations.GetElection2027.Output
    func getMyProfile(_ input: Operations.GetMyProfile.Input) async throws -> Operations.GetMyProfile.Output
    func createMyProfile(_ input: Operations.CreateMyProfile.Input) async throws -> Operations.CreateMyProfile.Output
    func updateMyProfile(_ input: Operations.UpdateMyProfile.Input) async throws -> Operations.UpdateMyProfile.Output
    func deleteMyAccount(_ input: Operations.DeleteMyAccount.Input) async throws -> Operations.DeleteMyAccount.Output
    func exportMyData(_ input: Operations.ExportMyData.Input) async throws -> Operations.ExportMyData.Output
    func listFollowedDeputies(_ input: Operations.ListFollowedDeputies.Input) async throws -> Operations.ListFollowedDeputies.Output
    func followDeputy(_ input: Operations.FollowDeputy.Input) async throws -> Operations.FollowDeputy.Output
    func unfollowDeputy(_ input: Operations.UnfollowDeputy.Input) async throws -> Operations.UnfollowDeputy.Output
    func listFollowedThemes(_ input: Operations.ListFollowedThemes.Input) async throws -> Operations.ListFollowedThemes.Output
    func followTheme(_ input: Operations.FollowTheme.Input) async throws -> Operations.FollowTheme.Output
    func unfollowTheme(_ input: Operations.UnfollowTheme.Input) async throws -> Operations.UnfollowTheme.Output
    func listBookmarks(_ input: Operations.ListBookmarks.Input) async throws -> Operations.ListBookmarks.Output
    func addBookmark(_ input: Operations.AddBookmark.Input) async throws -> Operations.AddBookmark.Output
    func removeBookmark(_ input: Operations.RemoveBookmark.Input) async throws -> Operations.RemoveBookmark.Output
    func getPreferences(_ input: Operations.GetPreferences.Input) async throws -> Operations.GetPreferences.Output
    func updatePreferences(_ input: Operations.UpdatePreferences.Input) async throws -> Operations.UpdatePreferences.Output
    func deletePreferences(_ input: Operations.DeletePreferences.Input) async throws -> Operations.DeletePreferences.Output
    func getAppConfig(_ input: Operations.GetAppConfig.Input) async throws -> Operations.GetAppConfig.Output
    func health(_ input: Operations.Health.Input) async throws -> Operations.Health.Output
    func healthFreshness(_ input: Operations.HealthFreshness.Input) async throws -> Operations.HealthFreshness.Output
}

extension APIProtocol {
    public func listDeputies(
        query: Operations.ListDeputies.Input.Query = .init(),
        headers: Operations.ListDeputies.Input.Headers = .init()
    ) async throws -> Operations.ListDeputies.Output {
        try await listDeputies(Operations.ListDeputies.Input(
            query: query,
            headers: headers
        ))
    }
    public func getDeputyStats(
        query: Operations.GetDeputyStats.Input.Query = .init(),
        headers: Operations.GetDeputyStats.Input.Headers = .init()
    ) async throws -> Operations.GetDeputyStats.Output {
        try await getDeputyStats(Operations.GetDeputyStats.Input(
            query: query,
            headers: headers
        ))
    }
    public func listScorecards(headers: Operations.ListScorecards.Input.Headers = .init()) async throws -> Operations.ListScorecards.Output {
        try await listScorecards(Operations.ListScorecards.Input(headers: headers))
    }
    public func exportScorecardsCsv(headers: Operations.ExportScorecardsCsv.Input.Headers = .init()) async throws -> Operations.ExportScorecardsCsv.Output {
        try await exportScorecardsCsv(Operations.ExportScorecardsCsv.Input(headers: headers))
    }
    public func getDeputy(
        path: Operations.GetDeputy.Input.Path,
        headers: Operations.GetDeputy.Input.Headers = .init()
    ) async throws -> Operations.GetDeputy.Output {
        try await getDeputy(Operations.GetDeputy.Input(
            path: path,
            headers: headers
        ))
    }
    public func getDeputyVotes(
        path: Operations.GetDeputyVotes.Input.Path,
        query: Operations.GetDeputyVotes.Input.Query = .init(),
        headers: Operations.GetDeputyVotes.Input.Headers = .init()
    ) async throws -> Operations.GetDeputyVotes.Output {
        try await getDeputyVotes(Operations.GetDeputyVotes.Input(
            path: path,
            query: query,
            headers: headers
        ))
    }
    public func exportDeputyVotesCsv(
        path: Operations.ExportDeputyVotesCsv.Input.Path,
        headers: Operations.ExportDeputyVotesCsv.Input.Headers = .init()
    ) async throws -> Operations.ExportDeputyVotesCsv.Output {
        try await exportDeputyVotesCsv(Operations.ExportDeputyVotesCsv.Input(
            path: path,
            headers: headers
        ))
    }
    public func getScorecard(
        path: Operations.GetScorecard.Input.Path,
        headers: Operations.GetScorecard.Input.Headers = .init()
    ) async throws -> Operations.GetScorecard.Output {
        try await getScorecard(Operations.GetScorecard.Input(
            path: path,
            headers: headers
        ))
    }
    public func getAlignment(
        path: Operations.GetAlignment.Input.Path,
        headers: Operations.GetAlignment.Input.Headers = .init()
    ) async throws -> Operations.GetAlignment.Output {
        try await getAlignment(Operations.GetAlignment.Input(
            path: path,
            headers: headers
        ))
    }
    public func getDissidentVotes(
        path: Operations.GetDissidentVotes.Input.Path,
        query: Operations.GetDissidentVotes.Input.Query = .init(),
        headers: Operations.GetDissidentVotes.Input.Headers = .init()
    ) async throws -> Operations.GetDissidentVotes.Output {
        try await getDissidentVotes(Operations.GetDissidentVotes.Input(
            path: path,
            query: query,
            headers: headers
        ))
    }
    public func getDivergingVotes(
        path: Operations.GetDivergingVotes.Input.Path,
        query: Operations.GetDivergingVotes.Input.Query,
        headers: Operations.GetDivergingVotes.Input.Headers = .init()
    ) async throws -> Operations.GetDivergingVotes.Output {
        try await getDivergingVotes(Operations.GetDivergingVotes.Input(
            path: path,
            query: query,
            headers: headers
        ))
    }
    public func getDepartment(
        path: Operations.GetDepartment.Input.Path,
        query: Operations.GetDepartment.Input.Query = .init(),
        headers: Operations.GetDepartment.Input.Headers = .init()
    ) async throws -> Operations.GetDepartment.Output {
        try await getDepartment(Operations.GetDepartment.Input(
            path: path,
            query: query,
            headers: headers
        ))
    }
    public func locateCirconscription(
        headers: Operations.LocateCirconscription.Input.Headers = .init(),
        body: Operations.LocateCirconscription.Input.Body
    ) async throws -> Operations.LocateCirconscription.Output {
        try await locateCirconscription(Operations.LocateCirconscription.Input(
            headers: headers,
            body: body
        ))
    }
    public func listAbroadCirconscriptions(headers: Operations.ListAbroadCirconscriptions.Input.Headers = .init()) async throws -> Operations.ListAbroadCirconscriptions.Output {
        try await listAbroadCirconscriptions(Operations.ListAbroadCirconscriptions.Input(headers: headers))
    }
    public func listGroups(headers: Operations.ListGroups.Input.Headers = .init()) async throws -> Operations.ListGroups.Output {
        try await listGroups(Operations.ListGroups.Input(headers: headers))
    }
    public func getGroup(
        path: Operations.GetGroup.Input.Path,
        query: Operations.GetGroup.Input.Query = .init(),
        headers: Operations.GetGroup.Input.Headers = .init()
    ) async throws -> Operations.GetGroup.Output {
        try await getGroup(Operations.GetGroup.Input(
            path: path,
            query: query,
            headers: headers
        ))
    }
    public func getTheme(
        path: Operations.GetTheme.Input.Path,
        query: Operations.GetTheme.Input.Query = .init(),
        headers: Operations.GetTheme.Input.Headers = .init()
    ) async throws -> Operations.GetTheme.Output {
        try await getTheme(Operations.GetTheme.Input(
            path: path,
            query: query,
            headers: headers
        ))
    }
    public func getQuestions(headers: Operations.GetQuestions.Input.Headers = .init()) async throws -> Operations.GetQuestions.Output {
        try await getQuestions(Operations.GetQuestions.Input(headers: headers))
    }
    public func getWeekly(headers: Operations.GetWeekly.Input.Headers = .init()) async throws -> Operations.GetWeekly.Output {
        try await getWeekly(Operations.GetWeekly.Input(headers: headers))
    }
    public func match(
        headers: Operations.Match.Input.Headers = .init(),
        body: Operations.Match.Input.Body
    ) async throws -> Operations.Match.Output {
        try await match(Operations.Match.Input(
            headers: headers,
            body: body
        ))
    }
    public func shareResult(
        headers: Operations.ShareResult.Input.Headers = .init(),
        body: Operations.ShareResult.Input.Body
    ) async throws -> Operations.ShareResult.Output {
        try await shareResult(Operations.ShareResult.Input(
            headers: headers,
            body: body
        ))
    }
    public func getQuizShare(
        path: Operations.GetQuizShare.Input.Path,
        headers: Operations.GetQuizShare.Input.Headers = .init()
    ) async throws -> Operations.GetQuizShare.Output {
        try await getQuizShare(Operations.GetQuizShare.Input(
            path: path,
            headers: headers
        ))
    }
    public func listVotes(
        query: Operations.ListVotes.Input.Query = .init(),
        headers: Operations.ListVotes.Input.Headers = .init()
    ) async throws -> Operations.ListVotes.Output {
        try await listVotes(Operations.ListVotes.Input(
            query: query,
            headers: headers
        ))
    }
    public func latestVotes(headers: Operations.LatestVotes.Input.Headers = .init()) async throws -> Operations.LatestVotes.Output {
        try await latestVotes(Operations.LatestVotes.Input(headers: headers))
    }
    public func exportVotePositionsCsv(
        path: Operations.ExportVotePositionsCsv.Input.Path,
        headers: Operations.ExportVotePositionsCsv.Input.Headers = .init()
    ) async throws -> Operations.ExportVotePositionsCsv.Output {
        try await exportVotePositionsCsv(Operations.ExportVotePositionsCsv.Input(
            path: path,
            headers: headers
        ))
    }
    public func getVote(
        path: Operations.GetVote.Input.Path,
        headers: Operations.GetVote.Input.Headers = .init()
    ) async throws -> Operations.GetVote.Output {
        try await getVote(Operations.GetVote.Input(
            path: path,
            headers: headers
        ))
    }
    public func listLois(
        query: Operations.ListLois.Input.Query = .init(),
        headers: Operations.ListLois.Input.Headers = .init()
    ) async throws -> Operations.ListLois.Output {
        try await listLois(Operations.ListLois.Input(
            query: query,
            headers: headers
        ))
    }
    public func getLoi(
        path: Operations.GetLoi.Input.Path,
        headers: Operations.GetLoi.Input.Headers = .init()
    ) async throws -> Operations.GetLoi.Output {
        try await getLoi(Operations.GetLoi.Input(
            path: path,
            headers: headers
        ))
    }
    public func listLoiAmendements(
        path: Operations.ListLoiAmendements.Input.Path,
        query: Operations.ListLoiAmendements.Input.Query = .init(),
        headers: Operations.ListLoiAmendements.Input.Headers = .init()
    ) async throws -> Operations.ListLoiAmendements.Output {
        try await listLoiAmendements(Operations.ListLoiAmendements.Input(
            path: path,
            query: query,
            headers: headers
        ))
    }
    public func search(
        headers: Operations.Search.Input.Headers = .init(),
        body: Operations.Search.Input.Body
    ) async throws -> Operations.Search.Output {
        try await search(Operations.Search.Input(
            headers: headers,
            body: body
        ))
    }
    public func shareAnswer(
        headers: Operations.ShareAnswer.Input.Headers = .init(),
        body: Operations.ShareAnswer.Input.Body
    ) async throws -> Operations.ShareAnswer.Output {
        try await shareAnswer(Operations.ShareAnswer.Input(
            headers: headers,
            body: body
        ))
    }
    public func getChatShare(
        path: Operations.GetChatShare.Input.Path,
        headers: Operations.GetChatShare.Input.Headers = .init()
    ) async throws -> Operations.GetChatShare.Output {
        try await getChatShare(Operations.GetChatShare.Input(
            path: path,
            headers: headers
        ))
    }
    public func verify(
        headers: Operations.Verify.Input.Headers = .init(),
        body: Operations.Verify.Input.Body
    ) async throws -> Operations.Verify.Output {
        try await verify(Operations.Verify.Input(
            headers: headers,
            body: body
        ))
    }
    public func getVerification(
        path: Operations.GetVerification.Input.Path,
        headers: Operations.GetVerification.Input.Headers = .init()
    ) async throws -> Operations.GetVerification.Output {
        try await getVerification(Operations.GetVerification.Input(
            path: path,
            headers: headers
        ))
    }
    public func getKeyUsage(headers: Operations.GetKeyUsage.Input.Headers = .init()) async throws -> Operations.GetKeyUsage.Output {
        try await getKeyUsage(Operations.GetKeyUsage.Input(headers: headers))
    }
    public func submitChatFeedback(
        headers: Operations.SubmitChatFeedback.Input.Headers = .init(),
        body: Operations.SubmitChatFeedback.Input.Body
    ) async throws -> Operations.SubmitChatFeedback.Output {
        try await submitChatFeedback(Operations.SubmitChatFeedback.Input(
            headers: headers,
            body: body
        ))
    }
    public func submitErrorReport(
        headers: Operations.SubmitErrorReport.Input.Headers = .init(),
        body: Operations.SubmitErrorReport.Input.Body
    ) async throws -> Operations.SubmitErrorReport.Output {
        try await submitErrorReport(Operations.SubmitErrorReport.Input(
            headers: headers,
            body: body
        ))
    }
    public func recordInstallEvent(
        headers: Operations.RecordInstallEvent.Input.Headers = .init(),
        body: Operations.RecordInstallEvent.Input.Body
    ) async throws -> Operations.RecordInstallEvent.Output {
        try await recordInstallEvent(Operations.RecordInstallEvent.Input(
            headers: headers,
            body: body
        ))
    }
    public func getAgenda(
        query: Operations.GetAgenda.Input.Query = .init(),
        headers: Operations.GetAgenda.Input.Headers = .init()
    ) async throws -> Operations.GetAgenda.Output {
        try await getAgenda(Operations.GetAgenda.Input(
            query: query,
            headers: headers
        ))
    }
    public func getFeed(
        query: Operations.GetFeed.Input.Query = .init(),
        headers: Operations.GetFeed.Input.Headers = .init()
    ) async throws -> Operations.GetFeed.Output {
        try await getFeed(Operations.GetFeed.Input(
            query: query,
            headers: headers
        ))
    }
    public func getFeedWeek(
        query: Operations.GetFeedWeek.Input.Query = .init(),
        headers: Operations.GetFeedWeek.Input.Headers = .init()
    ) async throws -> Operations.GetFeedWeek.Output {
        try await getFeedWeek(Operations.GetFeedWeek.Input(
            query: query,
            headers: headers
        ))
    }
    public func getElection2027(headers: Operations.GetElection2027.Input.Headers = .init()) async throws -> Operations.GetElection2027.Output {
        try await getElection2027(Operations.GetElection2027.Input(headers: headers))
    }
    public func getMyProfile(headers: Operations.GetMyProfile.Input.Headers = .init()) async throws -> Operations.GetMyProfile.Output {
        try await getMyProfile(Operations.GetMyProfile.Input(headers: headers))
    }
    public func createMyProfile(
        headers: Operations.CreateMyProfile.Input.Headers = .init(),
        body: Operations.CreateMyProfile.Input.Body? = nil
    ) async throws -> Operations.CreateMyProfile.Output {
        try await createMyProfile(Operations.CreateMyProfile.Input(
            headers: headers,
            body: body
        ))
    }
    public func updateMyProfile(
        headers: Operations.UpdateMyProfile.Input.Headers = .init(),
        body: Operations.UpdateMyProfile.Input.Body
    ) async throws -> Operations.UpdateMyProfile.Output {
        try await updateMyProfile(Operations.UpdateMyProfile.Input(
            headers: headers,
            body: body
        ))
    }
    public func deleteMyAccount() async throws -> Operations.DeleteMyAccount.Output {
        try await deleteMyAccount(Operations.DeleteMyAccount.Input())
    }
    public func exportMyData(headers: Operations.ExportMyData.Input.Headers = .init()) async throws -> Operations.ExportMyData.Output {
        try await exportMyData(Operations.ExportMyData.Input(headers: headers))
    }
    public func listFollowedDeputies(headers: Operations.ListFollowedDeputies.Input.Headers = .init()) async throws -> Operations.ListFollowedDeputies.Output {
        try await listFollowedDeputies(Operations.ListFollowedDeputies.Input(headers: headers))
    }
    public func followDeputy(
        path: Operations.FollowDeputy.Input.Path,
        headers: Operations.FollowDeputy.Input.Headers = .init()
    ) async throws -> Operations.FollowDeputy.Output {
        try await followDeputy(Operations.FollowDeputy.Input(
            path: path,
            headers: headers
        ))
    }
    public func unfollowDeputy(
        path: Operations.UnfollowDeputy.Input.Path,
        headers: Operations.UnfollowDeputy.Input.Headers = .init()
    ) async throws -> Operations.UnfollowDeputy.Output {
        try await unfollowDeputy(Operations.UnfollowDeputy.Input(
            path: path,
            headers: headers
        ))
    }
    public func listFollowedThemes(headers: Operations.ListFollowedThemes.Input.Headers = .init()) async throws -> Operations.ListFollowedThemes.Output {
        try await listFollowedThemes(Operations.ListFollowedThemes.Input(headers: headers))
    }
    public func followTheme(
        path: Operations.FollowTheme.Input.Path,
        headers: Operations.FollowTheme.Input.Headers = .init()
    ) async throws -> Operations.FollowTheme.Output {
        try await followTheme(Operations.FollowTheme.Input(
            path: path,
            headers: headers
        ))
    }
    public func unfollowTheme(
        path: Operations.UnfollowTheme.Input.Path,
        headers: Operations.UnfollowTheme.Input.Headers = .init()
    ) async throws -> Operations.UnfollowTheme.Output {
        try await unfollowTheme(Operations.UnfollowTheme.Input(
            path: path,
            headers: headers
        ))
    }
    public func listBookmarks(headers: Operations.ListBookmarks.Input.Headers = .init()) async throws -> Operations.ListBookmarks.Output {
        try await listBookmarks(Operations.ListBookmarks.Input(headers: headers))
    }
    public func addBookmark(
        path: Operations.AddBookmark.Input.Path,
        headers: Operations.AddBookmark.Input.Headers = .init()
    ) async throws -> Operations.AddBookmark.Output {
        try await addBookmark(Operations.AddBookmark.Input(
            path: path,
            headers: headers
        ))
    }
    public func removeBookmark(
        path: Operations.RemoveBookmark.Input.Path,
        headers: Operations.RemoveBookmark.Input.Headers = .init()
    ) async throws -> Operations.RemoveBookmark.Output {
        try await removeBookmark(Operations.RemoveBookmark.Input(
            path: path,
            headers: headers
        ))
    }
    public func getPreferences(headers: Operations.GetPreferences.Input.Headers = .init()) async throws -> Operations.GetPreferences.Output {
        try await getPreferences(Operations.GetPreferences.Input(headers: headers))
    }
    public func updatePreferences(
        headers: Operations.UpdatePreferences.Input.Headers = .init(),
        body: Operations.UpdatePreferences.Input.Body
    ) async throws -> Operations.UpdatePreferences.Output {
        try await updatePreferences(Operations.UpdatePreferences.Input(
            headers: headers,
            body: body
        ))
    }
    public func deletePreferences() async throws -> Operations.DeletePreferences.Output {
        try await deletePreferences(Operations.DeletePreferences.Input())
    }
    public func getAppConfig(headers: Operations.GetAppConfig.Input.Headers = .init()) async throws -> Operations.GetAppConfig.Output {
        try await getAppConfig(Operations.GetAppConfig.Input(headers: headers))
    }
    public func health(headers: Operations.Health.Input.Headers = .init()) async throws -> Operations.Health.Output {
        try await health(Operations.Health.Input(headers: headers))
    }
    public func healthFreshness(headers: Operations.HealthFreshness.Input.Headers = .init()) async throws -> Operations.HealthFreshness.Output {
        try await healthFreshness(Operations.HealthFreshness.Input(headers: headers))
    }
}

public enum Servers {}
