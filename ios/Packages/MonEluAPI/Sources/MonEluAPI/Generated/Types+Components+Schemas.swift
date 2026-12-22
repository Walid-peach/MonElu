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
extension Components {
    public enum Schemas {
        public struct AbroadSeat: Codable, Hashable, Sendable {
            public var departmentCode: Swift.String
            public var departmentName: Swift.String
            public var circonscription: Swift.Int
            public var label: Swift.String
            public var vacant: Swift.Bool
            public var deputy: Components.Schemas.DeputySummary?
            public var region: Swift.String
            public init(
                departmentCode: Swift.String,
                departmentName: Swift.String,
                circonscription: Swift.Int,
                label: Swift.String,
                vacant: Swift.Bool,
                deputy: Components.Schemas.DeputySummary? = nil,
                region: Swift.String
            ) {
                self.departmentCode = departmentCode
                self.departmentName = departmentName
                self.circonscription = circonscription
                self.label = label
                self.vacant = vacant
                self.deputy = deputy
                self.region = region
            }
            public enum CodingKeys: String, CodingKey {
                case departmentCode = "department_code"
                case departmentName = "department_name"
                case circonscription
                case label
                case vacant
                case deputy
                case region
            }
        }
        public struct AccountBookmark: Codable, Hashable, Sendable {
            public var voteId: Swift.String?
            public var voteTitle: Swift.String?
            public var votedAt: Foundation.Date?
            public var result: Swift.String?
            public var bookmarkedAt: Foundation.Date?
            public init(
                voteId: Swift.String? = nil,
                voteTitle: Swift.String? = nil,
                votedAt: Foundation.Date? = nil,
                result: Swift.String? = nil,
                bookmarkedAt: Foundation.Date? = nil
            ) {
                self.voteId = voteId
                self.voteTitle = voteTitle
                self.votedAt = votedAt
                self.result = result
                self.bookmarkedAt = bookmarkedAt
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case voteTitle = "vote_title"
                case votedAt = "voted_at"
                case result
                case bookmarkedAt = "bookmarked_at"
            }
        }
        public struct AccountExport: Codable, Hashable, Sendable {
            public var exportedAt: Foundation.Date?
            public var profile: Components.Schemas.AccountExportProfile?
            public var followedDeputies: [Components.Schemas.AccountExportFollowedDeputy]?
            public var followedThemes: [Components.Schemas.AccountExportFollowedTheme]?
            public var bookmarks: [Components.Schemas.AccountExportBookmark]?
            public var notificationPreferences: Components.Schemas.AccountExportNotificationPreferences?
            public init(
                exportedAt: Foundation.Date? = nil,
                profile: Components.Schemas.AccountExportProfile? = nil,
                followedDeputies: [Components.Schemas.AccountExportFollowedDeputy]? = nil,
                followedThemes: [Components.Schemas.AccountExportFollowedTheme]? = nil,
                bookmarks: [Components.Schemas.AccountExportBookmark]? = nil,
                notificationPreferences: Components.Schemas.AccountExportNotificationPreferences? = nil
            ) {
                self.exportedAt = exportedAt
                self.profile = profile
                self.followedDeputies = followedDeputies
                self.followedThemes = followedThemes
                self.bookmarks = bookmarks
                self.notificationPreferences = notificationPreferences
            }
            public enum CodingKeys: String, CodingKey {
                case exportedAt = "exported_at"
                case profile
                case followedDeputies = "followed_deputies"
                case followedThemes = "followed_themes"
                case bookmarks
                case notificationPreferences = "notification_preferences"
            }
        }
        public struct AccountExportBookmark: Codable, Hashable, Sendable {
            public var voteId: Swift.String?
            public var createdAt: Foundation.Date?
            public init(
                voteId: Swift.String? = nil,
                createdAt: Foundation.Date? = nil
            ) {
                self.voteId = voteId
                self.createdAt = createdAt
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case createdAt = "created_at"
            }
        }
        public struct AccountExportFollowedDeputy: Codable, Hashable, Sendable {
            public var deputyId: Swift.String?
            public var createdAt: Foundation.Date?
            public init(
                deputyId: Swift.String? = nil,
                createdAt: Foundation.Date? = nil
            ) {
                self.deputyId = deputyId
                self.createdAt = createdAt
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case createdAt = "created_at"
            }
        }
        public struct AccountExportFollowedTheme: Codable, Hashable, Sendable {
            public var themeSlug: Swift.String?
            public var createdAt: Foundation.Date?
            public init(
                themeSlug: Swift.String? = nil,
                createdAt: Foundation.Date? = nil
            ) {
                self.themeSlug = themeSlug
                self.createdAt = createdAt
            }
            public enum CodingKeys: String, CodingKey {
                case themeSlug = "theme_slug"
                case createdAt = "created_at"
            }
        }
        public struct AccountExportNotificationPreferences: Codable, Hashable, Sendable {
            public var followedDeputyVotes: Swift.Bool?
            public var followedThemeVotes: Swift.Bool?
            public var weeklyDigest: Swift.Bool?
            public var updatedAt: Foundation.Date?
            public init(
                followedDeputyVotes: Swift.Bool? = nil,
                followedThemeVotes: Swift.Bool? = nil,
                weeklyDigest: Swift.Bool? = nil,
                updatedAt: Foundation.Date? = nil
            ) {
                self.followedDeputyVotes = followedDeputyVotes
                self.followedThemeVotes = followedThemeVotes
                self.weeklyDigest = weeklyDigest
                self.updatedAt = updatedAt
            }
            public enum CodingKeys: String, CodingKey {
                case followedDeputyVotes = "followed_deputy_votes"
                case followedThemeVotes = "followed_theme_votes"
                case weeklyDigest = "weekly_digest"
                case updatedAt = "updated_at"
            }
        }
        public struct AccountExportProfile: Codable, Hashable, Sendable {
            public var id: Swift.String?
            public var displayName: Swift.String?
            public var preferredLanguage: Swift.String?
            public var departmentCode: Swift.String?
            public var circonscription: Swift.String?
            public var createdAt: Foundation.Date?
            public var updatedAt: Foundation.Date?
            public var authUserId: Swift.String?
            public init(
                id: Swift.String? = nil,
                displayName: Swift.String? = nil,
                preferredLanguage: Swift.String? = nil,
                departmentCode: Swift.String? = nil,
                circonscription: Swift.String? = nil,
                createdAt: Foundation.Date? = nil,
                updatedAt: Foundation.Date? = nil,
                authUserId: Swift.String? = nil
            ) {
                self.id = id
                self.displayName = displayName
                self.preferredLanguage = preferredLanguage
                self.departmentCode = departmentCode
                self.circonscription = circonscription
                self.createdAt = createdAt
                self.updatedAt = updatedAt
                self.authUserId = authUserId
            }
            public enum CodingKeys: String, CodingKey {
                case id
                case displayName = "display_name"
                case preferredLanguage = "preferred_language"
                case departmentCode = "department_code"
                case circonscription
                case createdAt = "created_at"
                case updatedAt = "updated_at"
                case authUserId = "auth_user_id"
            }
        }
        public struct AccountFollowedDeputy: Codable, Hashable, Sendable {
            public var deputyId: Swift.String?
            public var fullName: Swift.String?
            public var party: Swift.String?
            public var partyShort: Swift.String?
            public var department: Swift.String?
            public var circonscription: Swift.String?
            public var photoUrl: Swift.String?
            public var followedAt: Foundation.Date?
            public init(
                deputyId: Swift.String? = nil,
                fullName: Swift.String? = nil,
                party: Swift.String? = nil,
                partyShort: Swift.String? = nil,
                department: Swift.String? = nil,
                circonscription: Swift.String? = nil,
                photoUrl: Swift.String? = nil,
                followedAt: Foundation.Date? = nil
            ) {
                self.deputyId = deputyId
                self.fullName = fullName
                self.party = party
                self.partyShort = partyShort
                self.department = department
                self.circonscription = circonscription
                self.photoUrl = photoUrl
                self.followedAt = followedAt
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case fullName = "full_name"
                case party
                case partyShort = "party_short"
                case department
                case circonscription
                case photoUrl = "photo_url"
                case followedAt = "followed_at"
            }
        }
        public struct AccountFollowedTheme: Codable, Hashable, Sendable {
            public var slug: Swift.String?
            public var name: Swift.String?
            public var followedAt: Foundation.Date?
            public init(
                slug: Swift.String? = nil,
                name: Swift.String? = nil,
                followedAt: Foundation.Date? = nil
            ) {
                self.slug = slug
                self.name = name
                self.followedAt = followedAt
            }
            public enum CodingKeys: String, CodingKey {
                case slug
                case name
                case followedAt = "followed_at"
            }
        }
        public struct AccountNotificationPreferences: Codable, Hashable, Sendable {
            public var followedDeputyVotes: Swift.Bool?
            public var followedThemeVotes: Swift.Bool?
            public var weeklyDigest: Swift.Bool?
            public var updatedAt: Foundation.Date?
            public init(
                followedDeputyVotes: Swift.Bool? = nil,
                followedThemeVotes: Swift.Bool? = nil,
                weeklyDigest: Swift.Bool? = nil,
                updatedAt: Foundation.Date? = nil
            ) {
                self.followedDeputyVotes = followedDeputyVotes
                self.followedThemeVotes = followedThemeVotes
                self.weeklyDigest = weeklyDigest
                self.updatedAt = updatedAt
            }
            public enum CodingKeys: String, CodingKey {
                case followedDeputyVotes = "followed_deputy_votes"
                case followedThemeVotes = "followed_theme_votes"
                case weeklyDigest = "weekly_digest"
                case updatedAt = "updated_at"
            }
        }
        public struct AccountProfile: Codable, Hashable, Sendable {
            public var id: Swift.String?
            public var displayName: Swift.String?
            public var preferredLanguage: Swift.String?
            public var departmentCode: Swift.String?
            public var circonscription: Swift.String?
            public var createdAt: Foundation.Date?
            public var updatedAt: Foundation.Date?
            public init(
                id: Swift.String? = nil,
                displayName: Swift.String? = nil,
                preferredLanguage: Swift.String? = nil,
                departmentCode: Swift.String? = nil,
                circonscription: Swift.String? = nil,
                createdAt: Foundation.Date? = nil,
                updatedAt: Foundation.Date? = nil
            ) {
                self.id = id
                self.displayName = displayName
                self.preferredLanguage = preferredLanguage
                self.departmentCode = departmentCode
                self.circonscription = circonscription
                self.createdAt = createdAt
                self.updatedAt = updatedAt
            }
            public enum CodingKeys: String, CodingKey {
                case id
                case displayName = "display_name"
                case preferredLanguage = "preferred_language"
                case departmentCode = "department_code"
                case circonscription
                case createdAt = "created_at"
                case updatedAt = "updated_at"
            }
        }
        public struct AgendaDay: Codable, Hashable, Sendable {
            public var sittingDate: Swift.String
            public var items: [Components.Schemas.AgendaItem]
            public init(
                sittingDate: Swift.String,
                items: [Components.Schemas.AgendaItem]
            ) {
                self.sittingDate = sittingDate
                self.items = items
            }
            public enum CodingKeys: String, CodingKey {
                case sittingDate = "sitting_date"
                case items
            }
        }
        public struct AgendaItem: Codable, Hashable, Sendable {
            public var pointUid: Swift.String
            public var sittingStart: Foundation.Date
            public var sittingEnd: Foundation.Date?
            public var objet: Swift.String?
            public var pointType: Swift.String?
            public var summaryPlain: Swift.String?
            public var theme: Swift.String?
            public var dossierId: Swift.String?
            public var dossierTitle: Swift.String?
            public var dossierUrl: Swift.String?
            public var loisUrl: Swift.String?
            public var voteId: Swift.String?
            public var result: Swift.String?
            public init(
                pointUid: Swift.String,
                sittingStart: Foundation.Date,
                sittingEnd: Foundation.Date? = nil,
                objet: Swift.String? = nil,
                pointType: Swift.String? = nil,
                summaryPlain: Swift.String? = nil,
                theme: Swift.String? = nil,
                dossierId: Swift.String? = nil,
                dossierTitle: Swift.String? = nil,
                dossierUrl: Swift.String? = nil,
                loisUrl: Swift.String? = nil,
                voteId: Swift.String? = nil,
                result: Swift.String? = nil
            ) {
                self.pointUid = pointUid
                self.sittingStart = sittingStart
                self.sittingEnd = sittingEnd
                self.objet = objet
                self.pointType = pointType
                self.summaryPlain = summaryPlain
                self.theme = theme
                self.dossierId = dossierId
                self.dossierTitle = dossierTitle
                self.dossierUrl = dossierUrl
                self.loisUrl = loisUrl
                self.voteId = voteId
                self.result = result
            }
            public enum CodingKeys: String, CodingKey {
                case pointUid = "point_uid"
                case sittingStart = "sitting_start"
                case sittingEnd = "sitting_end"
                case objet
                case pointType = "point_type"
                case summaryPlain = "summary_plain"
                case theme
                case dossierId = "dossier_id"
                case dossierTitle = "dossier_title"
                case dossierUrl = "dossier_url"
                case loisUrl = "lois_url"
                case voteId = "vote_id"
                case result
            }
        }
        public struct AgendaResponse: Codable, Hashable, Sendable {
            public var fromDate: Swift.String
            public var toDate: Swift.String
            public var days: [Components.Schemas.AgendaDay]
            public init(
                fromDate: Swift.String,
                toDate: Swift.String,
                days: [Components.Schemas.AgendaDay]
            ) {
                self.fromDate = fromDate
                self.toDate = toDate
                self.days = days
            }
            public enum CodingKeys: String, CodingKey {
                case fromDate = "from_date"
                case toDate = "to_date"
                case days
            }
        }
        public struct ApiKeyUsageDay: Codable, Hashable, Sendable {
            public var endpoint: Swift.String
            public var day: Swift.String
            public var requestCount: Swift.Int
            public init(
                endpoint: Swift.String,
                day: Swift.String,
                requestCount: Swift.Int
            ) {
                self.endpoint = endpoint
                self.day = day
                self.requestCount = requestCount
            }
            public enum CodingKeys: String, CodingKey {
                case endpoint
                case day
                case requestCount = "request_count"
            }
        }
        public struct ApiKeyUsageResponse: Codable, Hashable, Sendable {
            public var label: Swift.String
            public var rateLimitMultiplier: Swift.Int
            public var items: [Components.Schemas.ApiKeyUsageDay]
            public init(
                label: Swift.String,
                rateLimitMultiplier: Swift.Int,
                items: [Components.Schemas.ApiKeyUsageDay]
            ) {
                self.label = label
                self.rateLimitMultiplier = rateLimitMultiplier
                self.items = items
            }
            public enum CodingKeys: String, CodingKey {
                case label
                case rateLimitMultiplier = "rate_limit_multiplier"
                case items
            }
        }
        public struct AppCaveat: Codable, Hashable, Sendable {
            public var id: Swift.String
            public var text: Swift.String
            public init(
                id: Swift.String,
                text: Swift.String
            ) {
                self.id = id
                self.text = text
            }
            public enum CodingKeys: String, CodingKey {
                case id
                case text
            }
        }
        public struct AppConfig: Codable, Hashable, Sendable {
            public var minIosVersion: Swift.String
            public var features: Components.Schemas.AppFeatures
            public var dataHorizon: Swift.String
            public var caveats: [Components.Schemas.AppCaveat]?
            public var siteUrl: Swift.String?
            public var election: Components.Schemas.AppElection?
            public init(
                minIosVersion: Swift.String,
                features: Components.Schemas.AppFeatures,
                dataHorizon: Swift.String,
                caveats: [Components.Schemas.AppCaveat]? = nil,
                siteUrl: Swift.String? = nil,
                election: Components.Schemas.AppElection? = nil
            ) {
                self.minIosVersion = minIosVersion
                self.features = features
                self.dataHorizon = dataHorizon
                self.caveats = caveats
                self.siteUrl = siteUrl
                self.election = election
            }
            public enum CodingKeys: String, CodingKey {
                case minIosVersion = "min_ios_version"
                case features
                case dataHorizon = "data_horizon"
                case caveats
                case siteUrl = "site_url"
                case election
            }
        }
        public struct AppElection: Codable, Hashable, Sendable {
            public var firstRoundLabel: Swift.String
            public var firstRoundDate: Swift.String?
            public var secondRoundDate: Swift.String?
            public var registrationDeadline: Swift.String?
            public init(
                firstRoundLabel: Swift.String,
                firstRoundDate: Swift.String? = nil,
                secondRoundDate: Swift.String? = nil,
                registrationDeadline: Swift.String? = nil
            ) {
                self.firstRoundLabel = firstRoundLabel
                self.firstRoundDate = firstRoundDate
                self.secondRoundDate = secondRoundDate
                self.registrationDeadline = registrationDeadline
            }
            public enum CodingKeys: String, CodingKey {
                case firstRoundLabel = "first_round_label"
                case firstRoundDate = "first_round_date"
                case secondRoundDate = "second_round_date"
                case registrationDeadline = "registration_deadline"
            }
        }
        public struct AppFeatures: Codable, Hashable, Sendable {
            public var chat: Swift.Bool?
            public var verify: Swift.Bool?
            public init(
                chat: Swift.Bool? = nil,
                verify: Swift.Bool? = nil
            ) {
                self.chat = chat
                self.verify = verify
            }
            public enum CodingKeys: String, CodingKey {
                case chat
                case verify
            }
        }
        public struct ChatFeedbackRequest: Codable, Hashable, Sendable {
            public var vote: Swift.String
            public var question: Swift.String
            public var answer: Swift.String
            public var sources: [Components.Schemas.ShareSourceItem]?
            public init(
                vote: Swift.String,
                question: Swift.String,
                answer: Swift.String,
                sources: [Components.Schemas.ShareSourceItem]? = nil
            ) {
                self.vote = vote
                self.question = question
                self.answer = answer
                self.sources = sources
            }
            public enum CodingKeys: String, CodingKey {
                case vote
                case question
                case answer
                case sources
            }
        }
        public struct CitationItem: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var title: Swift.String
            public var votedAt: Swift.String
            public var result: Swift.String?
            public var deputyPosition: Swift.String?
            public init(
                voteId: Swift.String,
                title: Swift.String,
                votedAt: Swift.String,
                result: Swift.String? = nil,
                deputyPosition: Swift.String? = nil
            ) {
                self.voteId = voteId
                self.title = title
                self.votedAt = votedAt
                self.result = result
                self.deputyPosition = deputyPosition
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case title
                case votedAt = "voted_at"
                case result
                case deputyPosition = "deputy_position"
            }
        }
        public struct DepartmentDeputy: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var fullName: Swift.String
            public var party: Swift.String?
            public var partyShort: Swift.String?
            public var department: Swift.String?
            public var circonscription: Swift.String?
            public var photoUrl: Swift.String?
            public var presenceRate: Swift.Double?
            public var solennelParticipationRate: Swift.Double?
            public var partyAlignmentRate: Swift.Double?
            public var dissidentRate: Swift.Double?
            public init(
                deputyId: Swift.String,
                fullName: Swift.String,
                party: Swift.String? = nil,
                partyShort: Swift.String? = nil,
                department: Swift.String? = nil,
                circonscription: Swift.String? = nil,
                photoUrl: Swift.String? = nil,
                presenceRate: Swift.Double? = nil,
                solennelParticipationRate: Swift.Double? = nil,
                partyAlignmentRate: Swift.Double? = nil,
                dissidentRate: Swift.Double? = nil
            ) {
                self.deputyId = deputyId
                self.fullName = fullName
                self.party = party
                self.partyShort = partyShort
                self.department = department
                self.circonscription = circonscription
                self.photoUrl = photoUrl
                self.presenceRate = presenceRate
                self.solennelParticipationRate = solennelParticipationRate
                self.partyAlignmentRate = partyAlignmentRate
                self.dissidentRate = dissidentRate
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case fullName = "full_name"
                case party
                case partyShort = "party_short"
                case department
                case circonscription
                case photoUrl = "photo_url"
                case presenceRate = "presence_rate"
                case solennelParticipationRate = "solennel_participation_rate"
                case partyAlignmentRate = "party_alignment_rate"
                case dissidentRate = "dissident_rate"
            }
        }
        public struct DepartmentDetail: Codable, Hashable, Sendable {
            public var code: Swift.String
            public var name: Swift.String
            public var deputyCount: Swift.Int
            public var deputies: [Components.Schemas.DepartmentDeputy]
            public var avgPresenceRate: Swift.Double?
            public var partyDistribution: [Components.Schemas.DepartmentPartyCount]
            public var mostDissident: Components.Schemas.DepartmentDeputy?
            public var splitVotes: [Components.Schemas.DepartmentSplitVote]
            public init(
                code: Swift.String,
                name: Swift.String,
                deputyCount: Swift.Int,
                deputies: [Components.Schemas.DepartmentDeputy],
                avgPresenceRate: Swift.Double? = nil,
                partyDistribution: [Components.Schemas.DepartmentPartyCount],
                mostDissident: Components.Schemas.DepartmentDeputy? = nil,
                splitVotes: [Components.Schemas.DepartmentSplitVote]
            ) {
                self.code = code
                self.name = name
                self.deputyCount = deputyCount
                self.deputies = deputies
                self.avgPresenceRate = avgPresenceRate
                self.partyDistribution = partyDistribution
                self.mostDissident = mostDissident
                self.splitVotes = splitVotes
            }
            public enum CodingKeys: String, CodingKey {
                case code
                case name
                case deputyCount = "deputy_count"
                case deputies
                case avgPresenceRate = "avg_presence_rate"
                case partyDistribution = "party_distribution"
                case mostDissident = "most_dissident"
                case splitVotes = "split_votes"
            }
        }
        public struct DepartmentPartyCount: Codable, Hashable, Sendable {
            public var party: Swift.String?
            public var count: Swift.Int
            public init(
                party: Swift.String? = nil,
                count: Swift.Int
            ) {
                self.party = party
                self.count = count
            }
            public enum CodingKeys: String, CodingKey {
                case party
                case count
            }
        }
        public struct DepartmentSplitVote: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var votedAt: Foundation.Date?
            public var voteTitle: Swift.String
            public var result: Swift.String?
            public var pour: Swift.Int
            public var contre: Swift.Int
            public var abstention: Swift.Int
            public init(
                voteId: Swift.String,
                votedAt: Foundation.Date? = nil,
                voteTitle: Swift.String,
                result: Swift.String? = nil,
                pour: Swift.Int,
                contre: Swift.Int,
                abstention: Swift.Int
            ) {
                self.voteId = voteId
                self.votedAt = votedAt
                self.voteTitle = voteTitle
                self.result = result
                self.pour = pour
                self.contre = contre
                self.abstention = abstention
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case votedAt = "voted_at"
                case voteTitle = "vote_title"
                case result
                case pour
                case contre
                case abstention
            }
        }
        public struct DeputyAlignment: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var fullName: Swift.String
            public var party: Swift.String?
            public var totalVotes: Swift.Int
            public var alignedVotes: Swift.Int
            public var dissidentVotes: Swift.Int
            public var partyAlignmentRate: Swift.Double
            public var dissidentRate: Swift.Double
            public var updatedAt: Foundation.Date?
            public init(
                deputyId: Swift.String,
                fullName: Swift.String,
                party: Swift.String? = nil,
                totalVotes: Swift.Int,
                alignedVotes: Swift.Int,
                dissidentVotes: Swift.Int,
                partyAlignmentRate: Swift.Double,
                dissidentRate: Swift.Double,
                updatedAt: Foundation.Date? = nil
            ) {
                self.deputyId = deputyId
                self.fullName = fullName
                self.party = party
                self.totalVotes = totalVotes
                self.alignedVotes = alignedVotes
                self.dissidentVotes = dissidentVotes
                self.partyAlignmentRate = partyAlignmentRate
                self.dissidentRate = dissidentRate
                self.updatedAt = updatedAt
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case fullName = "full_name"
                case party
                case totalVotes = "total_votes"
                case alignedVotes = "aligned_votes"
                case dissidentVotes = "dissident_votes"
                case partyAlignmentRate = "party_alignment_rate"
                case dissidentRate = "dissident_rate"
                case updatedAt = "updated_at"
            }
        }
        public struct DeputyDetail: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var fullName: Swift.String
            public var party: Swift.String?
            public var partyShort: Swift.String?
            public var department: Swift.String?
            public var circonscription: Swift.String?
            public var photoUrl: Swift.String?
            public var firstName: Swift.String
            public var lastName: Swift.String
            public var mandateStart: Swift.String?
            public var mandateEnd: Swift.String?
            public var ingestedAt: Foundation.Date?
            public init(
                deputyId: Swift.String,
                fullName: Swift.String,
                party: Swift.String? = nil,
                partyShort: Swift.String? = nil,
                department: Swift.String? = nil,
                circonscription: Swift.String? = nil,
                photoUrl: Swift.String? = nil,
                firstName: Swift.String,
                lastName: Swift.String,
                mandateStart: Swift.String? = nil,
                mandateEnd: Swift.String? = nil,
                ingestedAt: Foundation.Date? = nil
            ) {
                self.deputyId = deputyId
                self.fullName = fullName
                self.party = party
                self.partyShort = partyShort
                self.department = department
                self.circonscription = circonscription
                self.photoUrl = photoUrl
                self.firstName = firstName
                self.lastName = lastName
                self.mandateStart = mandateStart
                self.mandateEnd = mandateEnd
                self.ingestedAt = ingestedAt
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case fullName = "full_name"
                case party
                case partyShort = "party_short"
                case department
                case circonscription
                case photoUrl = "photo_url"
                case firstName = "first_name"
                case lastName = "last_name"
                case mandateStart = "mandate_start"
                case mandateEnd = "mandate_end"
                case ingestedAt = "ingested_at"
            }
        }
        public struct DeputyDissidentVotesResponse: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var total: Swift.Int
            public var items: [Components.Schemas.DissidentVoteItem]
            public init(
                deputyId: Swift.String,
                total: Swift.Int,
                items: [Components.Schemas.DissidentVoteItem]
            ) {
                self.deputyId = deputyId
                self.total = total
                self.items = items
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case total
                case items
            }
        }
        public struct DeputyDivergingVotesResponse: Codable, Hashable, Sendable {
            public var deputyAId: Swift.String
            public var deputyBId: Swift.String
            public var total: Swift.Int
            public var items: [Components.Schemas.DivergingVoteItem]
            public init(
                deputyAId: Swift.String,
                deputyBId: Swift.String,
                total: Swift.Int,
                items: [Components.Schemas.DivergingVoteItem]
            ) {
                self.deputyAId = deputyAId
                self.deputyBId = deputyBId
                self.total = total
                self.items = items
            }
            public enum CodingKeys: String, CodingKey {
                case deputyAId = "deputy_a_id"
                case deputyBId = "deputy_b_id"
                case total
                case items
            }
        }
        public struct DeputyListItem: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var fullName: Swift.String
            public var party: Swift.String?
            public var partyShort: Swift.String?
            public var department: Swift.String?
            public var circonscription: Swift.String?
            public var photoUrl: Swift.String?
            public var lastName: Swift.String?
            public init(
                deputyId: Swift.String,
                fullName: Swift.String,
                party: Swift.String? = nil,
                partyShort: Swift.String? = nil,
                department: Swift.String? = nil,
                circonscription: Swift.String? = nil,
                photoUrl: Swift.String? = nil,
                lastName: Swift.String? = nil
            ) {
                self.deputyId = deputyId
                self.fullName = fullName
                self.party = party
                self.partyShort = partyShort
                self.department = department
                self.circonscription = circonscription
                self.photoUrl = photoUrl
                self.lastName = lastName
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case fullName = "full_name"
                case party
                case partyShort = "party_short"
                case department
                case circonscription
                case photoUrl = "photo_url"
                case lastName = "last_name"
            }
        }
        public struct DeputyListResponse: Codable, Hashable, Sendable {
            public var total: Swift.Int
            public var limit: Swift.Int
            public var offset: Swift.Int
            public var items: [Components.Schemas.DeputyListItem]
            public init(
                total: Swift.Int,
                limit: Swift.Int,
                offset: Swift.Int,
                items: [Components.Schemas.DeputyListItem]
            ) {
                self.total = total
                self.limit = limit
                self.offset = offset
                self.items = items
            }
            public enum CodingKeys: String, CodingKey {
                case total
                case limit
                case offset
                case items
            }
        }
        public struct DeputyRef: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var name: Swift.String
            public var party: Swift.String?
            public init(
                deputyId: Swift.String,
                name: Swift.String,
                party: Swift.String? = nil
            ) {
                self.deputyId = deputyId
                self.name = name
                self.party = party
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case name
                case party
            }
        }
        public struct DeputyScorecard: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var fullName: Swift.String
            public var totalVotes: Swift.Int
            public var presentVotes: Swift.Int
            public var presenceRate: Swift.Double
            public var votesFor: Swift.Int
            public var votesAgainst: Swift.Int
            public var abstentions: Swift.Int
            public var votesForPct: Swift.Double
            public var abstentionPct: Swift.Double
            public var eligibleSolennels: Swift.Int
            public var solennelsCast: Swift.Int
            public var solennelParticipationRate: Swift.Double
            public var eligibleVotingDays: Swift.Int
            public var votingDaysPresent: Swift.Int
            public var votingDaysRate: Swift.Double
            public init(
                deputyId: Swift.String,
                fullName: Swift.String,
                totalVotes: Swift.Int,
                presentVotes: Swift.Int,
                presenceRate: Swift.Double,
                votesFor: Swift.Int,
                votesAgainst: Swift.Int,
                abstentions: Swift.Int,
                votesForPct: Swift.Double,
                abstentionPct: Swift.Double,
                eligibleSolennels: Swift.Int,
                solennelsCast: Swift.Int,
                solennelParticipationRate: Swift.Double,
                eligibleVotingDays: Swift.Int,
                votingDaysPresent: Swift.Int,
                votingDaysRate: Swift.Double
            ) {
                self.deputyId = deputyId
                self.fullName = fullName
                self.totalVotes = totalVotes
                self.presentVotes = presentVotes
                self.presenceRate = presenceRate
                self.votesFor = votesFor
                self.votesAgainst = votesAgainst
                self.abstentions = abstentions
                self.votesForPct = votesForPct
                self.abstentionPct = abstentionPct
                self.eligibleSolennels = eligibleSolennels
                self.solennelsCast = solennelsCast
                self.solennelParticipationRate = solennelParticipationRate
                self.eligibleVotingDays = eligibleVotingDays
                self.votingDaysPresent = votingDaysPresent
                self.votingDaysRate = votingDaysRate
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case fullName = "full_name"
                case totalVotes = "total_votes"
                case presentVotes = "present_votes"
                case presenceRate = "presence_rate"
                case votesFor = "votes_for"
                case votesAgainst = "votes_against"
                case abstentions
                case votesForPct = "votes_for_pct"
                case abstentionPct = "abstention_pct"
                case eligibleSolennels = "eligible_solennels"
                case solennelsCast = "solennels_cast"
                case solennelParticipationRate = "solennel_participation_rate"
                case eligibleVotingDays = "eligible_voting_days"
                case votingDaysPresent = "voting_days_present"
                case votingDaysRate = "voting_days_rate"
            }
        }
        public struct DeputyScorecardListResponse: Codable, Hashable, Sendable {
            public var total: Swift.Int
            public var items: [Components.Schemas.DeputyScorecardRow]
            public init(
                total: Swift.Int,
                items: [Components.Schemas.DeputyScorecardRow]
            ) {
                self.total = total
                self.items = items
            }
            public enum CodingKeys: String, CodingKey {
                case total
                case items
            }
        }
        public struct DeputyScorecardRow: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var fullName: Swift.String
            public var totalVotes: Swift.Int
            public var presentVotes: Swift.Int
            public var presenceRate: Swift.Double
            public var votesFor: Swift.Int
            public var votesAgainst: Swift.Int
            public var abstentions: Swift.Int
            public var votesForPct: Swift.Double
            public var abstentionPct: Swift.Double
            public var eligibleSolennels: Swift.Int
            public var solennelsCast: Swift.Int
            public var solennelParticipationRate: Swift.Double
            public var eligibleVotingDays: Swift.Int
            public var votingDaysPresent: Swift.Int
            public var votingDaysRate: Swift.Double
            public var party: Swift.String?
            public var partyShort: Swift.String?
            public var department: Swift.String?
            public init(
                deputyId: Swift.String,
                fullName: Swift.String,
                totalVotes: Swift.Int,
                presentVotes: Swift.Int,
                presenceRate: Swift.Double,
                votesFor: Swift.Int,
                votesAgainst: Swift.Int,
                abstentions: Swift.Int,
                votesForPct: Swift.Double,
                abstentionPct: Swift.Double,
                eligibleSolennels: Swift.Int,
                solennelsCast: Swift.Int,
                solennelParticipationRate: Swift.Double,
                eligibleVotingDays: Swift.Int,
                votingDaysPresent: Swift.Int,
                votingDaysRate: Swift.Double,
                party: Swift.String? = nil,
                partyShort: Swift.String? = nil,
                department: Swift.String? = nil
            ) {
                self.deputyId = deputyId
                self.fullName = fullName
                self.totalVotes = totalVotes
                self.presentVotes = presentVotes
                self.presenceRate = presenceRate
                self.votesFor = votesFor
                self.votesAgainst = votesAgainst
                self.abstentions = abstentions
                self.votesForPct = votesForPct
                self.abstentionPct = abstentionPct
                self.eligibleSolennels = eligibleSolennels
                self.solennelsCast = solennelsCast
                self.solennelParticipationRate = solennelParticipationRate
                self.eligibleVotingDays = eligibleVotingDays
                self.votingDaysPresent = votingDaysPresent
                self.votingDaysRate = votingDaysRate
                self.party = party
                self.partyShort = partyShort
                self.department = department
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case fullName = "full_name"
                case totalVotes = "total_votes"
                case presentVotes = "present_votes"
                case presenceRate = "presence_rate"
                case votesFor = "votes_for"
                case votesAgainst = "votes_against"
                case abstentions
                case votesForPct = "votes_for_pct"
                case abstentionPct = "abstention_pct"
                case eligibleSolennels = "eligible_solennels"
                case solennelsCast = "solennels_cast"
                case solennelParticipationRate = "solennel_participation_rate"
                case eligibleVotingDays = "eligible_voting_days"
                case votingDaysPresent = "voting_days_present"
                case votingDaysRate = "voting_days_rate"
                case party
                case partyShort = "party_short"
                case department
            }
        }
        public struct DeputyStats: Codable, Hashable, Sendable {
            public var avgPresenceRate: Swift.Double?
            public var avgSolennelParticipationRate: Swift.Double?
            public var avgVotingDaysRate: Swift.Double?
            public var avgVotesForPct: Swift.Double?
            public var avgAbstentionPct: Swift.Double?
            public init(
                avgPresenceRate: Swift.Double? = nil,
                avgSolennelParticipationRate: Swift.Double? = nil,
                avgVotingDaysRate: Swift.Double? = nil,
                avgVotesForPct: Swift.Double? = nil,
                avgAbstentionPct: Swift.Double? = nil
            ) {
                self.avgPresenceRate = avgPresenceRate
                self.avgSolennelParticipationRate = avgSolennelParticipationRate
                self.avgVotingDaysRate = avgVotingDaysRate
                self.avgVotesForPct = avgVotesForPct
                self.avgAbstentionPct = avgAbstentionPct
            }
            public enum CodingKeys: String, CodingKey {
                case avgPresenceRate = "avg_presence_rate"
                case avgSolennelParticipationRate = "avg_solennel_participation_rate"
                case avgVotingDaysRate = "avg_voting_days_rate"
                case avgVotesForPct = "avg_votes_for_pct"
                case avgAbstentionPct = "avg_abstention_pct"
            }
        }
        public struct DeputySummary: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var fullName: Swift.String
            public var party: Swift.String?
            public var partyShort: Swift.String?
            public var department: Swift.String?
            public var circonscription: Swift.String?
            public var photoUrl: Swift.String?
            public init(
                deputyId: Swift.String,
                fullName: Swift.String,
                party: Swift.String? = nil,
                partyShort: Swift.String? = nil,
                department: Swift.String? = nil,
                circonscription: Swift.String? = nil,
                photoUrl: Swift.String? = nil
            ) {
                self.deputyId = deputyId
                self.fullName = fullName
                self.party = party
                self.partyShort = partyShort
                self.department = department
                self.circonscription = circonscription
                self.photoUrl = photoUrl
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case fullName = "full_name"
                case party
                case partyShort = "party_short"
                case department
                case circonscription
                case photoUrl = "photo_url"
            }
        }
        public struct DeputyVoteItem: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var votedAt: Foundation.Date?
            public var voteTitle: Swift.String
            public var result: Swift.String?
            public var position: Swift.String
            public var summaryPlain: Swift.String?
            public var summaryBasis: Swift.String?
            public var scrutinKind: Swift.String?
            public init(
                voteId: Swift.String,
                votedAt: Foundation.Date? = nil,
                voteTitle: Swift.String,
                result: Swift.String? = nil,
                position: Swift.String,
                summaryPlain: Swift.String? = nil,
                summaryBasis: Swift.String? = nil,
                scrutinKind: Swift.String? = nil
            ) {
                self.voteId = voteId
                self.votedAt = votedAt
                self.voteTitle = voteTitle
                self.result = result
                self.position = position
                self.summaryPlain = summaryPlain
                self.summaryBasis = summaryBasis
                self.scrutinKind = scrutinKind
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case votedAt = "voted_at"
                case voteTitle = "vote_title"
                case result
                case position
                case summaryPlain = "summary_plain"
                case summaryBasis = "summary_basis"
                case scrutinKind = "scrutin_kind"
            }
        }
        public struct DeputyVotesResponse: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var total: Swift.Int
            public var items: [Components.Schemas.DeputyVoteItem]
            public init(
                deputyId: Swift.String,
                total: Swift.Int,
                items: [Components.Schemas.DeputyVoteItem]
            ) {
                self.deputyId = deputyId
                self.total = total
                self.items = items
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case total
                case items
            }
        }
        public struct DissidentVoteItem: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var votedAt: Foundation.Date?
            public var voteTitle: Swift.String
            public var result: Swift.String?
            public var position: Swift.String
            public var majorityPosition: Swift.String
            public init(
                voteId: Swift.String,
                votedAt: Foundation.Date? = nil,
                voteTitle: Swift.String,
                result: Swift.String? = nil,
                position: Swift.String,
                majorityPosition: Swift.String
            ) {
                self.voteId = voteId
                self.votedAt = votedAt
                self.voteTitle = voteTitle
                self.result = result
                self.position = position
                self.majorityPosition = majorityPosition
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case votedAt = "voted_at"
                case voteTitle = "vote_title"
                case result
                case position
                case majorityPosition = "majority_position"
            }
        }
        public struct DivergingVoteItem: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var votedAt: Foundation.Date?
            public var voteTitle: Swift.String
            public var result: Swift.String?
            public var summaryPlain: Swift.String?
            public var summaryBasis: Swift.String?
            public var positionA: Swift.String
            public var positionB: Swift.String
            public init(
                voteId: Swift.String,
                votedAt: Foundation.Date? = nil,
                voteTitle: Swift.String,
                result: Swift.String? = nil,
                summaryPlain: Swift.String? = nil,
                summaryBasis: Swift.String? = nil,
                positionA: Swift.String,
                positionB: Swift.String
            ) {
                self.voteId = voteId
                self.votedAt = votedAt
                self.voteTitle = voteTitle
                self.result = result
                self.summaryPlain = summaryPlain
                self.summaryBasis = summaryBasis
                self.positionA = positionA
                self.positionB = positionB
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case votedAt = "voted_at"
                case voteTitle = "vote_title"
                case result
                case summaryPlain = "summary_plain"
                case summaryBasis = "summary_basis"
                case positionA = "position_a"
                case positionB = "position_b"
            }
        }
        public struct Election2027Response: Codable, Hashable, Sendable {
            public var legislature: Components.Schemas.ElectionLegislatureFigures
            public var keyVotes: [Components.Schemas.ElectionKeyVote]?
            public var grid: [Components.Schemas.ElectionGridRow]?
            public init(
                legislature: Components.Schemas.ElectionLegislatureFigures,
                keyVotes: [Components.Schemas.ElectionKeyVote]? = nil,
                grid: [Components.Schemas.ElectionGridRow]? = nil
            ) {
                self.legislature = legislature
                self.keyVotes = keyVotes
                self.grid = grid
            }
            public enum CodingKeys: String, CodingKey {
                case legislature
                case keyVotes = "key_votes"
                case grid
            }
        }
        public struct ElectionGridCell: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var position: Swift.String?
            public var pour: Swift.Int
            public var contre: Swift.Int
            public var abstention: Swift.Int
            public init(
                voteId: Swift.String,
                position: Swift.String? = nil,
                pour: Swift.Int,
                contre: Swift.Int,
                abstention: Swift.Int
            ) {
                self.voteId = voteId
                self.position = position
                self.pour = pour
                self.contre = contre
                self.abstention = abstention
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case position
                case pour
                case contre
                case abstention
            }
        }
        public struct ElectionGridRow: Codable, Hashable, Sendable {
            public var slug: Swift.String?
            public var label: Swift.String
            public var partyShort: Swift.String?
            public var seats: Swift.Int
            public var cells: [Components.Schemas.ElectionGridCell]
            public init(
                slug: Swift.String? = nil,
                label: Swift.String,
                partyShort: Swift.String? = nil,
                seats: Swift.Int,
                cells: [Components.Schemas.ElectionGridCell]
            ) {
                self.slug = slug
                self.label = label
                self.partyShort = partyShort
                self.seats = seats
                self.cells = cells
            }
            public enum CodingKeys: String, CodingKey {
                case slug
                case label
                case partyShort = "party_short"
                case seats
                case cells
            }
        }
        public struct ElectionKeyVote: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var kind: Swift.String
            public var result: Swift.String?
            public var votedAt: Foundation.Date?
            public var title: Swift.String
            public var votesFor: Swift.Int
            public var abstentions: Swift.Int
            public var votesAgainst: Swift.Int
            public var margin: Swift.Int
            public var officialUrl: Swift.String?
            public init(
                voteId: Swift.String,
                kind: Swift.String,
                result: Swift.String? = nil,
                votedAt: Foundation.Date? = nil,
                title: Swift.String,
                votesFor: Swift.Int,
                abstentions: Swift.Int,
                votesAgainst: Swift.Int,
                margin: Swift.Int,
                officialUrl: Swift.String? = nil
            ) {
                self.voteId = voteId
                self.kind = kind
                self.result = result
                self.votedAt = votedAt
                self.title = title
                self.votesFor = votesFor
                self.abstentions = abstentions
                self.votesAgainst = votesAgainst
                self.margin = margin
                self.officialUrl = officialUrl
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case kind
                case result
                case votedAt = "voted_at"
                case title
                case votesFor = "votes_for"
                case abstentions
                case votesAgainst = "votes_against"
                case margin
                case officialUrl = "official_url"
            }
        }
        public struct ElectionLegislatureFigures: Codable, Hashable, Sendable {
            public var coverageStart: Swift.String
            public var scrutins: Swift.Int
            public var adoptedTexts: Swift.Int
            public var censureMotions: Swift.Int
            public var medianPresenceRate: Swift.Double?
            public init(
                coverageStart: Swift.String,
                scrutins: Swift.Int,
                adoptedTexts: Swift.Int,
                censureMotions: Swift.Int,
                medianPresenceRate: Swift.Double? = nil
            ) {
                self.coverageStart = coverageStart
                self.scrutins = scrutins
                self.adoptedTexts = adoptedTexts
                self.censureMotions = censureMotions
                self.medianPresenceRate = medianPresenceRate
            }
            public enum CodingKeys: String, CodingKey {
                case coverageStart = "coverage_start"
                case scrutins
                case adoptedTexts = "adopted_texts"
                case censureMotions = "censure_motions"
                case medianPresenceRate = "median_presence_rate"
            }
        }
        public struct ErrorReportRequest: Codable, Hashable, Sendable {
            public var entityType: Swift.String
            public var entityId: Swift.String?
            public var entityLabel: Swift.String?
            public var pageUrl: Swift.String?
            public var message: Swift.String
            public var email: Swift.String?
            public init(
                entityType: Swift.String,
                entityId: Swift.String? = nil,
                entityLabel: Swift.String? = nil,
                pageUrl: Swift.String? = nil,
                message: Swift.String,
                email: Swift.String? = nil
            ) {
                self.entityType = entityType
                self.entityId = entityId
                self.entityLabel = entityLabel
                self.pageUrl = pageUrl
                self.message = message
                self.email = email
            }
            public enum CodingKeys: String, CodingKey {
                case entityType = "entity_type"
                case entityId = "entity_id"
                case entityLabel = "entity_label"
                case pageUrl = "page_url"
                case message
                case email
            }
        }
        public struct FeedItem: Codable, Hashable, Sendable {
            public var _type: Swift.String
            public var scrutin: Components.Schemas.FeedScrutin?
            public var agenda: Components.Schemas.AgendaItem?
            public var rollup: Components.Schemas.FeedRollup?
            public init(
                _type: Swift.String,
                scrutin: Components.Schemas.FeedScrutin? = nil,
                agenda: Components.Schemas.AgendaItem? = nil,
                rollup: Components.Schemas.FeedRollup? = nil
            ) {
                self._type = _type
                self.scrutin = scrutin
                self.agenda = agenda
                self.rollup = rollup
            }
            public enum CodingKeys: String, CodingKey {
                case _type = "type"
                case scrutin
                case agenda
                case rollup
            }
        }
        public struct FeedPosition: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var position: Swift.String
            public init(
                deputyId: Swift.String,
                position: Swift.String
            ) {
                self.deputyId = deputyId
                self.position = position
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case position
            }
        }
        public struct FeedResponse: Codable, Hashable, Sendable {
            public var tab: Swift.String
            public var deputyId: Swift.String?
            public var deputyIds: [Swift.String]?
            public var themes: [Swift.String]
            public var requestedWeekStart: Swift.String
            public var weekStart: Swift.String
            public var weekEnd: Swift.String
            public var noSitting: Swift.Bool
            public var items: [Components.Schemas.FeedItem]
            public var latestByTheme: [Components.Schemas.FeedThemeLatest]?
            public init(
                tab: Swift.String,
                deputyId: Swift.String? = nil,
                deputyIds: [Swift.String]? = nil,
                themes: [Swift.String],
                requestedWeekStart: Swift.String,
                weekStart: Swift.String,
                weekEnd: Swift.String,
                noSitting: Swift.Bool,
                items: [Components.Schemas.FeedItem],
                latestByTheme: [Components.Schemas.FeedThemeLatest]? = nil
            ) {
                self.tab = tab
                self.deputyId = deputyId
                self.deputyIds = deputyIds
                self.themes = themes
                self.requestedWeekStart = requestedWeekStart
                self.weekStart = weekStart
                self.weekEnd = weekEnd
                self.noSitting = noSitting
                self.items = items
                self.latestByTheme = latestByTheme
            }
            public enum CodingKeys: String, CodingKey {
                case tab
                case deputyId = "deputy_id"
                case deputyIds = "deputy_ids"
                case themes
                case requestedWeekStart = "requested_week_start"
                case weekStart = "week_start"
                case weekEnd = "week_end"
                case noSitting = "no_sitting"
                case items
                case latestByTheme = "latest_by_theme"
            }
        }
        public struct FeedRollup: Codable, Hashable, Sendable {
            public var deputyId: Swift.String?
            public var total: Swift.Int
            public var amendement: Swift.Int
            public var article: Swift.Int
            public var autre: Swift.Int
            public var nonVotant: Swift.Int
            public init(
                deputyId: Swift.String? = nil,
                total: Swift.Int,
                amendement: Swift.Int,
                article: Swift.Int,
                autre: Swift.Int,
                nonVotant: Swift.Int
            ) {
                self.deputyId = deputyId
                self.total = total
                self.amendement = amendement
                self.article = article
                self.autre = autre
                self.nonVotant = nonVotant
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case total
                case amendement
                case article
                case autre
                case nonVotant = "non_votant"
            }
        }
        public struct FeedScrutin: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var votedAt: Foundation.Date?
            public var scrutinKind: Swift.String
            public var title: Swift.String
            public var summaryPlain: Swift.String?
            public var summaryBasis: Swift.String?
            public var theme: Swift.String?
            public var themeSlug: Swift.String?
            public var result: Swift.String?
            public var votesFor: Swift.Int?
            public var votesAgainst: Swift.Int?
            public var abstentions: Swift.Int?
            public var margin: Swift.Int?
            public var closest: Swift.Bool?
            public var deputyPosition: Swift.String?
            public var positions: [Components.Schemas.FeedPosition]?
            public var anUrl: Swift.String
            public var dossierId: Swift.String?
            public var loisUrl: Swift.String?
            public init(
                voteId: Swift.String,
                votedAt: Foundation.Date? = nil,
                scrutinKind: Swift.String,
                title: Swift.String,
                summaryPlain: Swift.String? = nil,
                summaryBasis: Swift.String? = nil,
                theme: Swift.String? = nil,
                themeSlug: Swift.String? = nil,
                result: Swift.String? = nil,
                votesFor: Swift.Int? = nil,
                votesAgainst: Swift.Int? = nil,
                abstentions: Swift.Int? = nil,
                margin: Swift.Int? = nil,
                closest: Swift.Bool? = nil,
                deputyPosition: Swift.String? = nil,
                positions: [Components.Schemas.FeedPosition]? = nil,
                anUrl: Swift.String,
                dossierId: Swift.String? = nil,
                loisUrl: Swift.String? = nil
            ) {
                self.voteId = voteId
                self.votedAt = votedAt
                self.scrutinKind = scrutinKind
                self.title = title
                self.summaryPlain = summaryPlain
                self.summaryBasis = summaryBasis
                self.theme = theme
                self.themeSlug = themeSlug
                self.result = result
                self.votesFor = votesFor
                self.votesAgainst = votesAgainst
                self.abstentions = abstentions
                self.margin = margin
                self.closest = closest
                self.deputyPosition = deputyPosition
                self.positions = positions
                self.anUrl = anUrl
                self.dossierId = dossierId
                self.loisUrl = loisUrl
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case votedAt = "voted_at"
                case scrutinKind = "scrutin_kind"
                case title
                case summaryPlain = "summary_plain"
                case summaryBasis = "summary_basis"
                case theme
                case themeSlug = "theme_slug"
                case result
                case votesFor = "votes_for"
                case votesAgainst = "votes_against"
                case abstentions
                case margin
                case closest
                case deputyPosition = "deputy_position"
                case positions
                case anUrl = "an_url"
                case dossierId = "dossier_id"
                case loisUrl = "lois_url"
            }
        }
        public struct FeedThemeLatest: Codable, Hashable, Sendable {
            public var themeSlug: Swift.String
            public var votedAt: Foundation.Date
            public init(
                themeSlug: Swift.String,
                votedAt: Foundation.Date
            ) {
                self.themeSlug = themeSlug
                self.votedAt = votedAt
            }
            public enum CodingKeys: String, CodingKey {
                case themeSlug = "theme_slug"
                case votedAt = "voted_at"
            }
        }
        public struct FeedWeekDeputy: Codable, Hashable, Sendable {
            public var cast: Swift.Int
            public var pour: Swift.Int
            public var contre: Swift.Int
            public var abstention: Swift.Int
            public var nonVotant: Swift.Int
            public init(
                cast: Swift.Int,
                pour: Swift.Int,
                contre: Swift.Int,
                abstention: Swift.Int,
                nonVotant: Swift.Int
            ) {
                self.cast = cast
                self.pour = pour
                self.contre = contre
                self.abstention = abstention
                self.nonVotant = nonVotant
            }
            public enum CodingKeys: String, CodingKey {
                case cast
                case pour
                case contre
                case abstention
                case nonVotant = "non_votant"
            }
        }
        public struct FeedWeekDeputyEntry: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var cast: Swift.Int
            public var pour: Swift.Int
            public var contre: Swift.Int
            public var abstention: Swift.Int
            public var nonVotant: Swift.Int
            public init(
                deputyId: Swift.String,
                cast: Swift.Int,
                pour: Swift.Int,
                contre: Swift.Int,
                abstention: Swift.Int,
                nonVotant: Swift.Int
            ) {
                self.deputyId = deputyId
                self.cast = cast
                self.pour = pour
                self.contre = contre
                self.abstention = abstention
                self.nonVotant = nonVotant
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case cast
                case pour
                case contre
                case abstention
                case nonVotant = "non_votant"
            }
        }
        public struct FeedWeekResponse: Codable, Hashable, Sendable {
            public var deputyId: Swift.String?
            public var deputyIds: [Swift.String]?
            public var requestedWeekStart: Swift.String
            public var weekStart: Swift.String
            public var weekEnd: Swift.String
            public var noSitting: Swift.Bool
            public var scrutins: Swift.Int
            public var lawsAdopted: Swift.Int
            public var lawsRejected: Swift.Int
            public var motionsAdopted: Swift.Int
            public var motionsRejected: Swift.Int
            public var deputy: Components.Schemas.FeedWeekDeputy?
            public var deputies: [Components.Schemas.FeedWeekDeputyEntry]?
            public var nextAgenda: Components.Schemas.AgendaItem?
            public init(
                deputyId: Swift.String? = nil,
                deputyIds: [Swift.String]? = nil,
                requestedWeekStart: Swift.String,
                weekStart: Swift.String,
                weekEnd: Swift.String,
                noSitting: Swift.Bool,
                scrutins: Swift.Int,
                lawsAdopted: Swift.Int,
                lawsRejected: Swift.Int,
                motionsAdopted: Swift.Int,
                motionsRejected: Swift.Int,
                deputy: Components.Schemas.FeedWeekDeputy? = nil,
                deputies: [Components.Schemas.FeedWeekDeputyEntry]? = nil,
                nextAgenda: Components.Schemas.AgendaItem? = nil
            ) {
                self.deputyId = deputyId
                self.deputyIds = deputyIds
                self.requestedWeekStart = requestedWeekStart
                self.weekStart = weekStart
                self.weekEnd = weekEnd
                self.noSitting = noSitting
                self.scrutins = scrutins
                self.lawsAdopted = lawsAdopted
                self.lawsRejected = lawsRejected
                self.motionsAdopted = motionsAdopted
                self.motionsRejected = motionsRejected
                self.deputy = deputy
                self.deputies = deputies
                self.nextAgenda = nextAgenda
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case deputyIds = "deputy_ids"
                case requestedWeekStart = "requested_week_start"
                case weekStart = "week_start"
                case weekEnd = "week_end"
                case noSitting = "no_sitting"
                case scrutins
                case lawsAdopted = "laws_adopted"
                case lawsRejected = "laws_rejected"
                case motionsAdopted = "motions_adopted"
                case motionsRejected = "motions_rejected"
                case deputy
                case deputies
                case nextAgenda = "next_agenda"
            }
        }
        public struct FeedbackResponse: Codable, Hashable, Sendable {
            public var status: Swift.String?
            public init(status: Swift.String? = nil) {
                self.status = status
            }
            public enum CodingKeys: String, CodingKey {
                case status
            }
        }
        public struct GroupDetail: Codable, Hashable, Sendable {
            public var slug: Swift.String
            public var name: Swift.String
            public var memberCount: Swift.Int
            public var seatRank: Swift.Int?
            public var members: [Components.Schemas.GroupMember]
            public var avgPresenceRate: Swift.Double?
            public var avgDissidentRate: Swift.Double?
            public var mostDissidentMembers: [Components.Schemas.GroupMember]?
            public var dividedVotes: [Components.Schemas.GroupVoteBreakdown]?
            public var recentScrutins: [Components.Schemas.GroupVoteBreakdown]?
            public init(
                slug: Swift.String,
                name: Swift.String,
                memberCount: Swift.Int,
                seatRank: Swift.Int? = nil,
                members: [Components.Schemas.GroupMember],
                avgPresenceRate: Swift.Double? = nil,
                avgDissidentRate: Swift.Double? = nil,
                mostDissidentMembers: [Components.Schemas.GroupMember]? = nil,
                dividedVotes: [Components.Schemas.GroupVoteBreakdown]? = nil,
                recentScrutins: [Components.Schemas.GroupVoteBreakdown]? = nil
            ) {
                self.slug = slug
                self.name = name
                self.memberCount = memberCount
                self.seatRank = seatRank
                self.members = members
                self.avgPresenceRate = avgPresenceRate
                self.avgDissidentRate = avgDissidentRate
                self.mostDissidentMembers = mostDissidentMembers
                self.dividedVotes = dividedVotes
                self.recentScrutins = recentScrutins
            }
            public enum CodingKeys: String, CodingKey {
                case slug
                case name
                case memberCount = "member_count"
                case seatRank = "seat_rank"
                case members
                case avgPresenceRate = "avg_presence_rate"
                case avgDissidentRate = "avg_dissident_rate"
                case mostDissidentMembers = "most_dissident_members"
                case dividedVotes = "divided_votes"
                case recentScrutins = "recent_scrutins"
            }
        }
        public struct GroupListResponse: Codable, Hashable, Sendable {
            public var items: [Components.Schemas.GroupSummary]
            public init(items: [Components.Schemas.GroupSummary]) {
                self.items = items
            }
            public enum CodingKeys: String, CodingKey {
                case items
            }
        }
        public struct GroupMember: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var fullName: Swift.String
            public var party: Swift.String?
            public var partyShort: Swift.String?
            public var department: Swift.String?
            public var circonscription: Swift.String?
            public var photoUrl: Swift.String?
            public var presenceRate: Swift.Double?
            public var dissidentRate: Swift.Double?
            public init(
                deputyId: Swift.String,
                fullName: Swift.String,
                party: Swift.String? = nil,
                partyShort: Swift.String? = nil,
                department: Swift.String? = nil,
                circonscription: Swift.String? = nil,
                photoUrl: Swift.String? = nil,
                presenceRate: Swift.Double? = nil,
                dissidentRate: Swift.Double? = nil
            ) {
                self.deputyId = deputyId
                self.fullName = fullName
                self.party = party
                self.partyShort = partyShort
                self.department = department
                self.circonscription = circonscription
                self.photoUrl = photoUrl
                self.presenceRate = presenceRate
                self.dissidentRate = dissidentRate
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case fullName = "full_name"
                case party
                case partyShort = "party_short"
                case department
                case circonscription
                case photoUrl = "photo_url"
                case presenceRate = "presence_rate"
                case dissidentRate = "dissident_rate"
            }
        }
        public struct GroupSummary: Codable, Hashable, Sendable {
            public var slug: Swift.String
            public var name: Swift.String
            public var partyShort: Swift.String?
            public var seatCount: Swift.Int
            public init(
                slug: Swift.String,
                name: Swift.String,
                partyShort: Swift.String? = nil,
                seatCount: Swift.Int
            ) {
                self.slug = slug
                self.name = name
                self.partyShort = partyShort
                self.seatCount = seatCount
            }
            public enum CodingKeys: String, CodingKey {
                case slug
                case name
                case partyShort = "party_short"
                case seatCount = "seat_count"
            }
        }
        public struct GroupVoteBreakdown: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var votedAt: Foundation.Date?
            public var voteTitle: Swift.String
            public var result: Swift.String?
            public var pour: Swift.Int
            public var contre: Swift.Int
            public var abstention: Swift.Int
            public var majorityPosition: Swift.String
            public init(
                voteId: Swift.String,
                votedAt: Foundation.Date? = nil,
                voteTitle: Swift.String,
                result: Swift.String? = nil,
                pour: Swift.Int,
                contre: Swift.Int,
                abstention: Swift.Int,
                majorityPosition: Swift.String
            ) {
                self.voteId = voteId
                self.votedAt = votedAt
                self.voteTitle = voteTitle
                self.result = result
                self.pour = pour
                self.contre = contre
                self.abstention = abstention
                self.majorityPosition = majorityPosition
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case votedAt = "voted_at"
                case voteTitle = "vote_title"
                case result
                case pour
                case contre
                case abstention
                case majorityPosition = "majority_position"
            }
        }
        public struct HTTPValidationError: Codable, Hashable, Sendable {
            public var detail: [Components.Schemas.ValidationError]?
            public init(detail: [Components.Schemas.ValidationError]? = nil) {
                self.detail = detail
            }
            public enum CodingKeys: String, CodingKey {
                case detail
            }
        }
        public struct InstallEventRequest: Codable, Hashable, Sendable {
            @frozen public enum EventPayload: String, Codable, Hashable, Sendable, CaseIterable {
                case installSectionTap = "install_section_tap"
                case menuEntryTap = "menu_entry_tap"
                case installPromptAvailable = "install_prompt_available"
                case installPromptShown = "install_prompt_shown"
                case installPromptAccepted = "install_prompt_accepted"
                case installPromptDismissed = "install_prompt_dismissed"
                case appInstalled = "app_installed"
                case appStoreBadgeTap = "app_store_badge_tap"
                case standaloneVisit = "standalone_visit"
            }
            public var event: Components.Schemas.InstallEventRequest.EventPayload
            @frozen public enum PlatformPayload: String, Codable, Hashable, Sendable, CaseIterable {
                case android = "android"
                case ios = "ios"
                case other = "other"
            }
            public var platform: Components.Schemas.InstallEventRequest.PlatformPayload?
            public init(
                event: Components.Schemas.InstallEventRequest.EventPayload,
                platform: Components.Schemas.InstallEventRequest.PlatformPayload? = nil
            ) {
                self.event = event
                self.platform = platform
            }
            public enum CodingKeys: String, CodingKey {
                case event
                case platform
            }
        }
        public struct InstallEventResponse: Codable, Hashable, Sendable {
            public var status: Swift.String?
            public init(status: Swift.String? = nil) {
                self.status = status
            }
            public enum CodingKeys: String, CodingKey {
                case status
            }
        }
        public struct LocateRequest: Codable, Hashable, Sendable {
            public var lat: Swift.Double
            public var lon: Swift.Double
            public init(
                lat: Swift.Double,
                lon: Swift.Double
            ) {
                self.lat = lat
                self.lon = lon
            }
            public enum CodingKeys: String, CodingKey {
                case lat
                case lon
            }
        }
        public struct LocateResponse: Codable, Hashable, Sendable {
            public var uncertain: Swift.Bool
            public var seats: [Components.Schemas.Seat]
            public init(
                uncertain: Swift.Bool,
                seats: [Components.Schemas.Seat]
            ) {
                self.uncertain = uncertain
                self.seats = seats
            }
            public enum CodingKeys: String, CodingKey {
                case uncertain
                case seats
            }
        }
        public struct LoiActe: Codable, Hashable, Sendable {
            public var acteUid: Swift.String
            public var parentUid: Swift.String?
            public var depth: Swift.Int
            public var ordinal: Swift.Int
            public var codeActe: Swift.String
            public var libelle: Swift.String?
            public var dateActe: Swift.String?
            public var statutLabel: Swift.String?
            public var scrutins: [Components.Schemas.LoiScrutin]?
            public var amendementCount: Swift.Int?
            public var articleCount: Swift.Int?
            public init(
                acteUid: Swift.String,
                parentUid: Swift.String? = nil,
                depth: Swift.Int,
                ordinal: Swift.Int,
                codeActe: Swift.String,
                libelle: Swift.String? = nil,
                dateActe: Swift.String? = nil,
                statutLabel: Swift.String? = nil,
                scrutins: [Components.Schemas.LoiScrutin]? = nil,
                amendementCount: Swift.Int? = nil,
                articleCount: Swift.Int? = nil
            ) {
                self.acteUid = acteUid
                self.parentUid = parentUid
                self.depth = depth
                self.ordinal = ordinal
                self.codeActe = codeActe
                self.libelle = libelle
                self.dateActe = dateActe
                self.statutLabel = statutLabel
                self.scrutins = scrutins
                self.amendementCount = amendementCount
                self.articleCount = articleCount
            }
            public enum CodingKeys: String, CodingKey {
                case acteUid = "acte_uid"
                case parentUid = "parent_uid"
                case depth
                case ordinal
                case codeActe = "code_acte"
                case libelle
                case dateActe = "date_acte"
                case statutLabel = "statut_label"
                case scrutins
                case amendementCount = "amendement_count"
                case articleCount = "article_count"
            }
        }
        public struct LoiAmendementScrutin: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var votedAt: Foundation.Date?
            public var voteTitle: Swift.String?
            public var scrutinKind: Swift.String?
            public var result: Swift.String?
            public var votesFor: Swift.Int?
            public var votesAgainst: Swift.Int?
            public var abstentions: Swift.Int?
            public var totalVoters: Swift.Int?
            public var acteUid: Swift.String?
            public init(
                voteId: Swift.String,
                votedAt: Foundation.Date? = nil,
                voteTitle: Swift.String? = nil,
                scrutinKind: Swift.String? = nil,
                result: Swift.String? = nil,
                votesFor: Swift.Int? = nil,
                votesAgainst: Swift.Int? = nil,
                abstentions: Swift.Int? = nil,
                totalVoters: Swift.Int? = nil,
                acteUid: Swift.String? = nil
            ) {
                self.voteId = voteId
                self.votedAt = votedAt
                self.voteTitle = voteTitle
                self.scrutinKind = scrutinKind
                self.result = result
                self.votesFor = votesFor
                self.votesAgainst = votesAgainst
                self.abstentions = abstentions
                self.totalVoters = totalVoters
                self.acteUid = acteUid
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case votedAt = "voted_at"
                case voteTitle = "vote_title"
                case scrutinKind = "scrutin_kind"
                case result
                case votesFor = "votes_for"
                case votesAgainst = "votes_against"
                case abstentions
                case totalVoters = "total_voters"
                case acteUid = "acte_uid"
            }
        }
        public struct LoiAmendementsResponse: Codable, Hashable, Sendable {
            public var dossierUid: Swift.String
            public var acteUid: Swift.String?
            public var total: Swift.Int
            public var limit: Swift.Int
            public var offset: Swift.Int
            public var items: [Components.Schemas.LoiAmendementScrutin]
            public init(
                dossierUid: Swift.String,
                acteUid: Swift.String? = nil,
                total: Swift.Int,
                limit: Swift.Int,
                offset: Swift.Int,
                items: [Components.Schemas.LoiAmendementScrutin]
            ) {
                self.dossierUid = dossierUid
                self.acteUid = acteUid
                self.total = total
                self.limit = limit
                self.offset = offset
                self.items = items
            }
            public enum CodingKeys: String, CodingKey {
                case dossierUid = "dossier_uid"
                case acteUid = "acte_uid"
                case total
                case limit
                case offset
                case items
            }
        }
        public struct LoiDetail: Codable, Hashable, Sendable {
            public var dossierUid: Swift.String
            public var titre: Swift.String?
            public var procedureLabel: Swift.String?
            public var initiateur: Swift.String?
            public var status: Swift.String?
            public var statusLabel: Swift.String?
            public var currentStage: Swift.String?
            public var parcoursStart: Swift.String?
            public var parcoursEnd: Swift.String?
            public var anDossierUrl: Swift.String?
            public var scrutinCoverageStart: Swift.String?
            public var parcoursPredatesCoverage: Swift.Bool?
            public var firstScrutinAt: Swift.String?
            public var amendementCount: Swift.Int?
            public var articleCount: Swift.Int?
            public var parcours: [Components.Schemas.LoiActe]?
            public var unattachedScrutins: [Components.Schemas.LoiScrutin]?
            public var unattachedCollapsedCount: Swift.Int?
            public init(
                dossierUid: Swift.String,
                titre: Swift.String? = nil,
                procedureLabel: Swift.String? = nil,
                initiateur: Swift.String? = nil,
                status: Swift.String? = nil,
                statusLabel: Swift.String? = nil,
                currentStage: Swift.String? = nil,
                parcoursStart: Swift.String? = nil,
                parcoursEnd: Swift.String? = nil,
                anDossierUrl: Swift.String? = nil,
                scrutinCoverageStart: Swift.String? = nil,
                parcoursPredatesCoverage: Swift.Bool? = nil,
                firstScrutinAt: Swift.String? = nil,
                amendementCount: Swift.Int? = nil,
                articleCount: Swift.Int? = nil,
                parcours: [Components.Schemas.LoiActe]? = nil,
                unattachedScrutins: [Components.Schemas.LoiScrutin]? = nil,
                unattachedCollapsedCount: Swift.Int? = nil
            ) {
                self.dossierUid = dossierUid
                self.titre = titre
                self.procedureLabel = procedureLabel
                self.initiateur = initiateur
                self.status = status
                self.statusLabel = statusLabel
                self.currentStage = currentStage
                self.parcoursStart = parcoursStart
                self.parcoursEnd = parcoursEnd
                self.anDossierUrl = anDossierUrl
                self.scrutinCoverageStart = scrutinCoverageStart
                self.parcoursPredatesCoverage = parcoursPredatesCoverage
                self.firstScrutinAt = firstScrutinAt
                self.amendementCount = amendementCount
                self.articleCount = articleCount
                self.parcours = parcours
                self.unattachedScrutins = unattachedScrutins
                self.unattachedCollapsedCount = unattachedCollapsedCount
            }
            public enum CodingKeys: String, CodingKey {
                case dossierUid = "dossier_uid"
                case titre
                case procedureLabel = "procedure_label"
                case initiateur
                case status
                case statusLabel = "status_label"
                case currentStage = "current_stage"
                case parcoursStart = "parcours_start"
                case parcoursEnd = "parcours_end"
                case anDossierUrl = "an_dossier_url"
                case scrutinCoverageStart = "scrutin_coverage_start"
                case parcoursPredatesCoverage = "parcours_predates_coverage"
                case firstScrutinAt = "first_scrutin_at"
                case amendementCount = "amendement_count"
                case articleCount = "article_count"
                case parcours
                case unattachedScrutins = "unattached_scrutins"
                case unattachedCollapsedCount = "unattached_collapsed_count"
            }
        }
        public struct LoiListItem: Codable, Hashable, Sendable {
            public var dossierUid: Swift.String
            public var titre: Swift.String?
            public var status: Swift.String?
            public var statusLabel: Swift.String?
            public var currentStage: Swift.String?
            public var parcoursStart: Swift.String?
            public var parcoursEnd: Swift.String?
            public var lastScrutinAt: Foundation.Date?
            public var scrutinCount: Swift.Int?
            public var headlineScrutinCount: Swift.Int?
            public var theme: Swift.String?
            public var loisUrl: Swift.String?
            public init(
                dossierUid: Swift.String,
                titre: Swift.String? = nil,
                status: Swift.String? = nil,
                statusLabel: Swift.String? = nil,
                currentStage: Swift.String? = nil,
                parcoursStart: Swift.String? = nil,
                parcoursEnd: Swift.String? = nil,
                lastScrutinAt: Foundation.Date? = nil,
                scrutinCount: Swift.Int? = nil,
                headlineScrutinCount: Swift.Int? = nil,
                theme: Swift.String? = nil,
                loisUrl: Swift.String? = nil
            ) {
                self.dossierUid = dossierUid
                self.titre = titre
                self.status = status
                self.statusLabel = statusLabel
                self.currentStage = currentStage
                self.parcoursStart = parcoursStart
                self.parcoursEnd = parcoursEnd
                self.lastScrutinAt = lastScrutinAt
                self.scrutinCount = scrutinCount
                self.headlineScrutinCount = headlineScrutinCount
                self.theme = theme
                self.loisUrl = loisUrl
            }
            public enum CodingKeys: String, CodingKey {
                case dossierUid = "dossier_uid"
                case titre
                case status
                case statusLabel = "status_label"
                case currentStage = "current_stage"
                case parcoursStart = "parcours_start"
                case parcoursEnd = "parcours_end"
                case lastScrutinAt = "last_scrutin_at"
                case scrutinCount = "scrutin_count"
                case headlineScrutinCount = "headline_scrutin_count"
                case theme
                case loisUrl = "lois_url"
            }
        }
        public struct LoiListResponse: Codable, Hashable, Sendable {
            public var total: Swift.Int
            public var limit: Swift.Int
            public var offset: Swift.Int
            public var items: [Components.Schemas.LoiListItem]
            public init(
                total: Swift.Int,
                limit: Swift.Int,
                offset: Swift.Int,
                items: [Components.Schemas.LoiListItem]
            ) {
                self.total = total
                self.limit = limit
                self.offset = offset
                self.items = items
            }
            public enum CodingKeys: String, CodingKey {
                case total
                case limit
                case offset
                case items
            }
        }
        public struct LoiScrutin: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var votedAt: Foundation.Date?
            public var voteTitle: Swift.String?
            public var scrutinKind: Swift.String?
            public var result: Swift.String?
            public var votesFor: Swift.Int?
            public var votesAgainst: Swift.Int?
            public var abstentions: Swift.Int?
            public var totalVoters: Swift.Int?
            public var summaryPlain: Swift.String?
            public var summaryBasis: Swift.String?
            public var theme: Swift.String?
            public init(
                voteId: Swift.String,
                votedAt: Foundation.Date? = nil,
                voteTitle: Swift.String? = nil,
                scrutinKind: Swift.String? = nil,
                result: Swift.String? = nil,
                votesFor: Swift.Int? = nil,
                votesAgainst: Swift.Int? = nil,
                abstentions: Swift.Int? = nil,
                totalVoters: Swift.Int? = nil,
                summaryPlain: Swift.String? = nil,
                summaryBasis: Swift.String? = nil,
                theme: Swift.String? = nil
            ) {
                self.voteId = voteId
                self.votedAt = votedAt
                self.voteTitle = voteTitle
                self.scrutinKind = scrutinKind
                self.result = result
                self.votesFor = votesFor
                self.votesAgainst = votesAgainst
                self.abstentions = abstentions
                self.totalVoters = totalVoters
                self.summaryPlain = summaryPlain
                self.summaryBasis = summaryBasis
                self.theme = theme
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case votedAt = "voted_at"
                case voteTitle = "vote_title"
                case scrutinKind = "scrutin_kind"
                case result
                case votesFor = "votes_for"
                case votesAgainst = "votes_against"
                case abstentions
                case totalVoters = "total_voters"
                case summaryPlain = "summary_plain"
                case summaryBasis = "summary_basis"
                case theme
            }
        }
        public struct NotificationPreferencesUpdate: Codable, Hashable, Sendable {
            public var followedDeputyVotes: Swift.Bool?
            public var followedThemeVotes: Swift.Bool?
            public var weeklyDigest: Swift.Bool?
            public init(
                followedDeputyVotes: Swift.Bool? = nil,
                followedThemeVotes: Swift.Bool? = nil,
                weeklyDigest: Swift.Bool? = nil
            ) {
                self.followedDeputyVotes = followedDeputyVotes
                self.followedThemeVotes = followedThemeVotes
                self.weeklyDigest = weeklyDigest
            }
            public enum CodingKeys: String, CodingKey {
                case followedDeputyVotes = "followed_deputy_votes"
                case followedThemeVotes = "followed_theme_votes"
                case weeklyDigest = "weekly_digest"
            }
            public init(from decoder: any Swift.Decoder) throws {
                let container = try decoder.container(keyedBy: CodingKeys.self)
                self.followedDeputyVotes = try container.decodeIfPresent(
                    Swift.Bool.self,
                    forKey: .followedDeputyVotes
                )
                self.followedThemeVotes = try container.decodeIfPresent(
                    Swift.Bool.self,
                    forKey: .followedThemeVotes
                )
                self.weeklyDigest = try container.decodeIfPresent(
                    Swift.Bool.self,
                    forKey: .weeklyDigest
                )
                try decoder.ensureNoAdditionalProperties(knownKeys: [
                    "followed_deputy_votes",
                    "followed_theme_votes",
                    "weekly_digest"
                ])
            }
        }
        public struct ProfileFields: Codable, Hashable, Sendable {
            public var displayName: Swift.String?
            @frozen public enum PreferredLanguagePayload: String, Codable, Hashable, Sendable, CaseIterable {
                case fr = "fr"
                case en = "en"
            }
            public var preferredLanguage: Components.Schemas.ProfileFields.PreferredLanguagePayload?
            public var departmentCode: Swift.String?
            public var circonscription: Swift.String?
            public init(
                displayName: Swift.String? = nil,
                preferredLanguage: Components.Schemas.ProfileFields.PreferredLanguagePayload? = nil,
                departmentCode: Swift.String? = nil,
                circonscription: Swift.String? = nil
            ) {
                self.displayName = displayName
                self.preferredLanguage = preferredLanguage
                self.departmentCode = departmentCode
                self.circonscription = circonscription
            }
            public enum CodingKeys: String, CodingKey {
                case displayName = "display_name"
                case preferredLanguage = "preferred_language"
                case departmentCode = "department_code"
                case circonscription
            }
            public init(from decoder: any Swift.Decoder) throws {
                let container = try decoder.container(keyedBy: CodingKeys.self)
                self.displayName = try container.decodeIfPresent(
                    Swift.String.self,
                    forKey: .displayName
                )
                self.preferredLanguage = try container.decodeIfPresent(
                    Components.Schemas.ProfileFields.PreferredLanguagePayload.self,
                    forKey: .preferredLanguage
                )
                self.departmentCode = try container.decodeIfPresent(
                    Swift.String.self,
                    forKey: .departmentCode
                )
                self.circonscription = try container.decodeIfPresent(
                    Swift.String.self,
                    forKey: .circonscription
                )
                try decoder.ensureNoAdditionalProperties(knownKeys: [
                    "display_name",
                    "preferred_language",
                    "department_code",
                    "circonscription"
                ])
            }
        }
        public struct QuizAnswer: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            @frozen public enum PositionPayload: String, Codable, Hashable, Sendable, CaseIterable {
                case pour = "pour"
                case contre = "contre"
                case abstention = "abstention"
            }
            public var position: Components.Schemas.QuizAnswer.PositionPayload
            public init(
                voteId: Swift.String,
                position: Components.Schemas.QuizAnswer.PositionPayload
            ) {
                self.voteId = voteId
                self.position = position
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case position
            }
        }
        public struct QuizDepartmentResult: Codable, Hashable, Sendable {
            public var code: Swift.String
            public var name: Swift.String
            public var deputies: [Components.Schemas.QuizDeputyMatch]
            public init(
                code: Swift.String,
                name: Swift.String,
                deputies: [Components.Schemas.QuizDeputyMatch]
            ) {
                self.code = code
                self.name = name
                self.deputies = deputies
            }
            public enum CodingKeys: String, CodingKey {
                case code
                case name
                case deputies
            }
        }
        public struct QuizDeputyMatch: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var fullName: Swift.String?
            public var party: Swift.String?
            public var partyShort: Swift.String?
            public var department: Swift.String?
            public var photoUrl: Swift.String?
            public var agreementPct: Swift.Double?
            public var matches: Swift.Int
            public var compared: Swift.Int
            public var detail: [Components.Schemas.QuizVoteDetail]?
            public init(
                deputyId: Swift.String,
                fullName: Swift.String? = nil,
                party: Swift.String? = nil,
                partyShort: Swift.String? = nil,
                department: Swift.String? = nil,
                photoUrl: Swift.String? = nil,
                agreementPct: Swift.Double? = nil,
                matches: Swift.Int,
                compared: Swift.Int,
                detail: [Components.Schemas.QuizVoteDetail]? = nil
            ) {
                self.deputyId = deputyId
                self.fullName = fullName
                self.party = party
                self.partyShort = partyShort
                self.department = department
                self.photoUrl = photoUrl
                self.agreementPct = agreementPct
                self.matches = matches
                self.compared = compared
                self.detail = detail
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case fullName = "full_name"
                case party
                case partyShort = "party_short"
                case department
                case photoUrl = "photo_url"
                case agreementPct = "agreement_pct"
                case matches
                case compared
                case detail
            }
        }
        public struct QuizGroupAlignment: Codable, Hashable, Sendable {
            public var party: Swift.String
            public var partyShort: Swift.String?
            public var agreementPct: Swift.Double
            public var matches: Swift.Int
            public var compared: Swift.Int
            public var deputyCount: Swift.Int
            public init(
                party: Swift.String,
                partyShort: Swift.String? = nil,
                agreementPct: Swift.Double,
                matches: Swift.Int,
                compared: Swift.Int,
                deputyCount: Swift.Int
            ) {
                self.party = party
                self.partyShort = partyShort
                self.agreementPct = agreementPct
                self.matches = matches
                self.compared = compared
                self.deputyCount = deputyCount
            }
            public enum CodingKeys: String, CodingKey {
                case party
                case partyShort = "party_short"
                case agreementPct = "agreement_pct"
                case matches
                case compared
                case deputyCount = "deputy_count"
            }
        }
        public struct QuizMatchRequest: Codable, Hashable, Sendable {
            public var answers: [Components.Schemas.QuizAnswer]
            public var department: Swift.String?
            public var focusDeputyId: Swift.String?
            public init(
                answers: [Components.Schemas.QuizAnswer],
                department: Swift.String? = nil,
                focusDeputyId: Swift.String? = nil
            ) {
                self.answers = answers
                self.department = department
                self.focusDeputyId = focusDeputyId
            }
            public enum CodingKeys: String, CodingKey {
                case answers
                case department
                case focusDeputyId = "focus_deputy_id"
            }
        }
        public struct QuizMatchResponse: Codable, Hashable, Sendable {
            public var version: Swift.String
            public var answered: Swift.Int
            public var eligibleDeputies: Swift.Int
            public var topMatches: [Components.Schemas.QuizDeputyMatch]
            public var opposite: Components.Schemas.QuizDeputyMatch?
            public var groups: [Components.Schemas.QuizGroupAlignment]
            public var myDepartment: Components.Schemas.QuizDepartmentResult?
            public var focus: Components.Schemas.QuizDeputyMatch?
            public var themes: Components.Schemas.QuizThemeSummary?
            public init(
                version: Swift.String,
                answered: Swift.Int,
                eligibleDeputies: Swift.Int,
                topMatches: [Components.Schemas.QuizDeputyMatch],
                opposite: Components.Schemas.QuizDeputyMatch? = nil,
                groups: [Components.Schemas.QuizGroupAlignment],
                myDepartment: Components.Schemas.QuizDepartmentResult? = nil,
                focus: Components.Schemas.QuizDeputyMatch? = nil,
                themes: Components.Schemas.QuizThemeSummary? = nil
            ) {
                self.version = version
                self.answered = answered
                self.eligibleDeputies = eligibleDeputies
                self.topMatches = topMatches
                self.opposite = opposite
                self.groups = groups
                self.myDepartment = myDepartment
                self.focus = focus
                self.themes = themes
            }
            public enum CodingKeys: String, CodingKey {
                case version
                case answered
                case eligibleDeputies = "eligible_deputies"
                case topMatches = "top_matches"
                case opposite
                case groups
                case myDepartment = "my_department"
                case focus
                case themes
            }
        }
        public struct QuizQuestion: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var theme: Swift.String
            public var question: Swift.String
            public var context: Swift.String
            public var votesFor: Swift.Int?
            public var votesAgainst: Swift.Int?
            public var abstentions: Swift.Int?
            public var result: Swift.String?
            public var voteDate: Swift.String?
            public init(
                voteId: Swift.String,
                theme: Swift.String,
                question: Swift.String,
                context: Swift.String,
                votesFor: Swift.Int? = nil,
                votesAgainst: Swift.Int? = nil,
                abstentions: Swift.Int? = nil,
                result: Swift.String? = nil,
                voteDate: Swift.String? = nil
            ) {
                self.voteId = voteId
                self.theme = theme
                self.question = question
                self.context = context
                self.votesFor = votesFor
                self.votesAgainst = votesAgainst
                self.abstentions = abstentions
                self.result = result
                self.voteDate = voteDate
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case theme
                case question
                case context
                case votesFor = "votes_for"
                case votesAgainst = "votes_against"
                case abstentions
                case result
                case voteDate = "vote_date"
            }
        }
        public struct QuizQuestionsResponse: Codable, Hashable, Sendable {
            public var version: Swift.String
            public var count: Swift.Int
            public var questions: [Components.Schemas.QuizQuestion]
            public init(
                version: Swift.String,
                count: Swift.Int,
                questions: [Components.Schemas.QuizQuestion]
            ) {
                self.version = version
                self.count = count
                self.questions = questions
            }
            public enum CodingKeys: String, CodingKey {
                case version
                case count
                case questions
            }
        }
        public struct QuizShareRequest: Codable, Hashable, Sendable {
            public var answers: [Components.Schemas.QuizAnswer]
            public var department: Swift.String?
            public var focusDeputyId: Swift.String?
            public var includeAnswers: Swift.Bool?
            public init(
                answers: [Components.Schemas.QuizAnswer],
                department: Swift.String? = nil,
                focusDeputyId: Swift.String? = nil,
                includeAnswers: Swift.Bool? = nil
            ) {
                self.answers = answers
                self.department = department
                self.focusDeputyId = focusDeputyId
                self.includeAnswers = includeAnswers
            }
            public enum CodingKeys: String, CodingKey {
                case answers
                case department
                case focusDeputyId = "focus_deputy_id"
                case includeAnswers = "include_answers"
            }
        }
        public struct QuizShareResponse: Codable, Hashable, Sendable {
            public var id: Swift.String
            public var result: Components.Schemas.QuizShareResult
            public var sharedAt: Swift.String
            public var shareUrl: Swift.String
            public init(
                id: Swift.String,
                result: Components.Schemas.QuizShareResult,
                sharedAt: Swift.String,
                shareUrl: Swift.String
            ) {
                self.id = id
                self.result = result
                self.sharedAt = sharedAt
                self.shareUrl = shareUrl
            }
            public enum CodingKeys: String, CodingKey {
                case id
                case result
                case sharedAt = "shared_at"
                case shareUrl = "share_url"
            }
        }
        public struct QuizShareResult: Codable, Hashable, Sendable {
            public var version: Swift.String
            public var answered: Swift.Int
            public var eligibleDeputies: Swift.Int
            public var topMatches: [Components.Schemas.QuizDeputyMatch]
            public var opposite: Components.Schemas.QuizDeputyMatch?
            public var groups: [Components.Schemas.QuizGroupAlignment]
            public var myDepartment: Components.Schemas.QuizDepartmentResult?
            public var focus: Components.Schemas.QuizDeputyMatch?
            public var themes: Components.Schemas.QuizThemeSummary?
            public var answers: [Components.Schemas.QuizAnswer]?
            public init(
                version: Swift.String,
                answered: Swift.Int,
                eligibleDeputies: Swift.Int,
                topMatches: [Components.Schemas.QuizDeputyMatch],
                opposite: Components.Schemas.QuizDeputyMatch? = nil,
                groups: [Components.Schemas.QuizGroupAlignment],
                myDepartment: Components.Schemas.QuizDepartmentResult? = nil,
                focus: Components.Schemas.QuizDeputyMatch? = nil,
                themes: Components.Schemas.QuizThemeSummary? = nil,
                answers: [Components.Schemas.QuizAnswer]? = nil
            ) {
                self.version = version
                self.answered = answered
                self.eligibleDeputies = eligibleDeputies
                self.topMatches = topMatches
                self.opposite = opposite
                self.groups = groups
                self.myDepartment = myDepartment
                self.focus = focus
                self.themes = themes
                self.answers = answers
            }
            public enum CodingKeys: String, CodingKey {
                case version
                case answered
                case eligibleDeputies = "eligible_deputies"
                case topMatches = "top_matches"
                case opposite
                case groups
                case myDepartment = "my_department"
                case focus
                case themes
                case answers
            }
        }
        public struct QuizThemeSummary: Codable, Hashable, Sendable {
            public var supported: [Swift.String]
            public var opposed: [Swift.String]
            public init(
                supported: [Swift.String],
                opposed: [Swift.String]
            ) {
                self.supported = supported
                self.opposed = opposed
            }
            public enum CodingKeys: String, CodingKey {
                case supported
                case opposed
            }
        }
        public struct QuizVoteDetail: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            @frozen public enum DeputyPositionPayload: String, Codable, Hashable, Sendable, CaseIterable {
                case pour = "pour"
                case contre = "contre"
                case abstention = "abstention"
            }
            public var deputyPosition: Components.Schemas.QuizVoteDetail.DeputyPositionPayload?
            public init(
                voteId: Swift.String,
                deputyPosition: Components.Schemas.QuizVoteDetail.DeputyPositionPayload? = nil
            ) {
                self.voteId = voteId
                self.deputyPosition = deputyPosition
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case deputyPosition = "deputy_position"
            }
        }
        public struct QuizWeeklyQuestion: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var question: Swift.String
            public var voteTitle: Swift.String
            public var votesFor: Swift.Int?
            public var votesAgainst: Swift.Int?
            public var abstentions: Swift.Int?
            public var result: Swift.String?
            public var voteDate: Swift.String?
            public init(
                voteId: Swift.String,
                question: Swift.String,
                voteTitle: Swift.String,
                votesFor: Swift.Int? = nil,
                votesAgainst: Swift.Int? = nil,
                abstentions: Swift.Int? = nil,
                result: Swift.String? = nil,
                voteDate: Swift.String? = nil
            ) {
                self.voteId = voteId
                self.question = question
                self.voteTitle = voteTitle
                self.votesFor = votesFor
                self.votesAgainst = votesAgainst
                self.abstentions = abstentions
                self.result = result
                self.voteDate = voteDate
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case question
                case voteTitle = "vote_title"
                case votesFor = "votes_for"
                case votesAgainst = "votes_against"
                case abstentions
                case result
                case voteDate = "vote_date"
            }
        }
        public struct SearchRequest: Codable, Hashable, Sendable {
            public var question: Swift.String
            public var deputyId: Swift.String?
            @frozen public enum ChunkTypePayload: String, Codable, Hashable, Sendable, CaseIterable {
                case vote = "vote"
                case deputy = "deputy"
            }
            public var chunkType: Components.Schemas.SearchRequest.ChunkTypePayload?
            public init(
                question: Swift.String,
                deputyId: Swift.String? = nil,
                chunkType: Components.Schemas.SearchRequest.ChunkTypePayload? = nil
            ) {
                self.question = question
                self.deputyId = deputyId
                self.chunkType = chunkType
            }
            public enum CodingKeys: String, CodingKey {
                case question
                case deputyId = "deputy_id"
                case chunkType = "chunk_type"
            }
        }
        public struct SearchResponse: Codable, Hashable, Sendable {
            public var answer: Swift.String
            public var question: Swift.String
            public var chunksRetrieved: Swift.Int
            public var sources: [Components.Schemas.SourceItem]
            public var queryType: Swift.String?
            public var confidence: Swift.String?
            public var dataSource: Swift.String?
            public var caveat: Swift.String?
            @frozen public enum SuggestedActionPayload: String, Codable, Hashable, Sendable, CaseIterable {
                case verify = "verify"
            }
            public var suggestedAction: Components.Schemas.SearchResponse.SuggestedActionPayload?
            public init(
                answer: Swift.String,
                question: Swift.String,
                chunksRetrieved: Swift.Int,
                sources: [Components.Schemas.SourceItem],
                queryType: Swift.String? = nil,
                confidence: Swift.String? = nil,
                dataSource: Swift.String? = nil,
                caveat: Swift.String? = nil,
                suggestedAction: Components.Schemas.SearchResponse.SuggestedActionPayload? = nil
            ) {
                self.answer = answer
                self.question = question
                self.chunksRetrieved = chunksRetrieved
                self.sources = sources
                self.queryType = queryType
                self.confidence = confidence
                self.dataSource = dataSource
                self.caveat = caveat
                self.suggestedAction = suggestedAction
            }
            public enum CodingKeys: String, CodingKey {
                case answer
                case question
                case chunksRetrieved = "chunks_retrieved"
                case sources
                case queryType = "query_type"
                case confidence
                case dataSource = "data_source"
                case caveat
                case suggestedAction = "suggested_action"
            }
        }
        public struct Seat: Codable, Hashable, Sendable {
            public var departmentCode: Swift.String
            public var departmentName: Swift.String
            public var circonscription: Swift.Int
            public var label: Swift.String
            public var vacant: Swift.Bool
            public var deputy: Components.Schemas.DeputySummary?
            public init(
                departmentCode: Swift.String,
                departmentName: Swift.String,
                circonscription: Swift.Int,
                label: Swift.String,
                vacant: Swift.Bool,
                deputy: Components.Schemas.DeputySummary? = nil
            ) {
                self.departmentCode = departmentCode
                self.departmentName = departmentName
                self.circonscription = circonscription
                self.label = label
                self.vacant = vacant
                self.deputy = deputy
            }
            public enum CodingKeys: String, CodingKey {
                case departmentCode = "department_code"
                case departmentName = "department_name"
                case circonscription
                case label
                case vacant
                case deputy
            }
        }
        public struct ShareRequest: Codable, Hashable, Sendable {
            public var question: Swift.String
            public var answer: Swift.String
            public var sources: [Components.Schemas.ShareSourceItem]?
            public var confidence: Swift.String?
            public var dataSource: Swift.String?
            public var caveat: Swift.String?
            public init(
                question: Swift.String,
                answer: Swift.String,
                sources: [Components.Schemas.ShareSourceItem]? = nil,
                confidence: Swift.String? = nil,
                dataSource: Swift.String? = nil,
                caveat: Swift.String? = nil
            ) {
                self.question = question
                self.answer = answer
                self.sources = sources
                self.confidence = confidence
                self.dataSource = dataSource
                self.caveat = caveat
            }
            public enum CodingKeys: String, CodingKey {
                case question
                case answer
                case sources
                case confidence
                case dataSource = "data_source"
                case caveat
            }
        }
        public struct ShareResponse: Codable, Hashable, Sendable {
            public var id: Swift.String
            public var question: Swift.String
            public var answer: Swift.String
            public struct SourcesPayloadPayload: Codable, Hashable, Sendable {
                public var additionalProperties: OpenAPIRuntime.OpenAPIObjectContainer
                public init(additionalProperties: OpenAPIRuntime.OpenAPIObjectContainer = .init()) {
                    self.additionalProperties = additionalProperties
                }
                public init(from decoder: any Swift.Decoder) throws {
                    additionalProperties = try decoder.decodeAdditionalProperties(knownKeys: [])
                }
                public func encode(to encoder: any Swift.Encoder) throws {
                    try encoder.encodeAdditionalProperties(additionalProperties)
                }
            }
            public typealias SourcesPayload = [Components.Schemas.ShareResponse.SourcesPayloadPayload]
            public var sources: Components.Schemas.ShareResponse.SourcesPayload
            public var confidence: Swift.String?
            public var dataSource: Swift.String?
            public var caveat: Swift.String?
            public var sharedAt: Swift.String
            public var shareUrl: Swift.String
            public init(
                id: Swift.String,
                question: Swift.String,
                answer: Swift.String,
                sources: Components.Schemas.ShareResponse.SourcesPayload,
                confidence: Swift.String? = nil,
                dataSource: Swift.String? = nil,
                caveat: Swift.String? = nil,
                sharedAt: Swift.String,
                shareUrl: Swift.String
            ) {
                self.id = id
                self.question = question
                self.answer = answer
                self.sources = sources
                self.confidence = confidence
                self.dataSource = dataSource
                self.caveat = caveat
                self.sharedAt = sharedAt
                self.shareUrl = shareUrl
            }
            public enum CodingKeys: String, CodingKey {
                case id
                case question
                case answer
                case sources
                case confidence
                case dataSource = "data_source"
                case caveat
                case sharedAt = "shared_at"
                case shareUrl = "share_url"
            }
        }
        public struct ShareSourceItem: Codable, Hashable, Sendable {
            public var content: Swift.String
            public struct MetadataPayload: Codable, Hashable, Sendable {
                public var additionalProperties: OpenAPIRuntime.OpenAPIObjectContainer
                public init(additionalProperties: OpenAPIRuntime.OpenAPIObjectContainer = .init()) {
                    self.additionalProperties = additionalProperties
                }
                public init(from decoder: any Swift.Decoder) throws {
                    additionalProperties = try decoder.decodeAdditionalProperties(knownKeys: [])
                }
                public func encode(to encoder: any Swift.Encoder) throws {
                    try encoder.encodeAdditionalProperties(additionalProperties)
                }
            }
            public var metadata: Components.Schemas.ShareSourceItem.MetadataPayload?
            public var similarity: Swift.Double?
            public init(
                content: Swift.String,
                metadata: Components.Schemas.ShareSourceItem.MetadataPayload? = nil,
                similarity: Swift.Double? = nil
            ) {
                self.content = content
                self.metadata = metadata
                self.similarity = similarity
            }
            public enum CodingKeys: String, CodingKey {
                case content
                case metadata
                case similarity
            }
        }
        public struct SourceItem: Codable, Hashable, Sendable {
            public var content: Swift.String
            public struct MetadataPayload: Codable, Hashable, Sendable {
                public var additionalProperties: OpenAPIRuntime.OpenAPIObjectContainer
                public init(additionalProperties: OpenAPIRuntime.OpenAPIObjectContainer = .init()) {
                    self.additionalProperties = additionalProperties
                }
                public init(from decoder: any Swift.Decoder) throws {
                    additionalProperties = try decoder.decodeAdditionalProperties(knownKeys: [])
                }
                public func encode(to encoder: any Swift.Encoder) throws {
                    try encoder.encodeAdditionalProperties(additionalProperties)
                }
            }
            public var metadata: Components.Schemas.SourceItem.MetadataPayload
            public var similarity: Swift.Double
            public init(
                content: Swift.String,
                metadata: Components.Schemas.SourceItem.MetadataPayload,
                similarity: Swift.Double
            ) {
                self.content = content
                self.metadata = metadata
                self.similarity = similarity
            }
            public enum CodingKeys: String, CodingKey {
                case content
                case metadata
                case similarity
            }
        }
        public struct ThemeDetail: Codable, Hashable, Sendable {
            public var slug: Swift.String
            public var name: Swift.String
            public var voteCount: Swift.Int
            public var adoptionRate: Swift.Double?
            public var mostDividedVote: Components.Schemas.ThemeMostDividedVote?
            public var partyPositions: [Components.Schemas.ThemePartyPosition]
            public var limit: Swift.Int
            public var offset: Swift.Int
            public var votes: [Components.Schemas.ThemeVoteItem]
            public init(
                slug: Swift.String,
                name: Swift.String,
                voteCount: Swift.Int,
                adoptionRate: Swift.Double? = nil,
                mostDividedVote: Components.Schemas.ThemeMostDividedVote? = nil,
                partyPositions: [Components.Schemas.ThemePartyPosition],
                limit: Swift.Int,
                offset: Swift.Int,
                votes: [Components.Schemas.ThemeVoteItem]
            ) {
                self.slug = slug
                self.name = name
                self.voteCount = voteCount
                self.adoptionRate = adoptionRate
                self.mostDividedVote = mostDividedVote
                self.partyPositions = partyPositions
                self.limit = limit
                self.offset = offset
                self.votes = votes
            }
            public enum CodingKeys: String, CodingKey {
                case slug
                case name
                case voteCount = "vote_count"
                case adoptionRate = "adoption_rate"
                case mostDividedVote = "most_divided_vote"
                case partyPositions = "party_positions"
                case limit
                case offset
                case votes
            }
        }
        public struct ThemeMostDividedVote: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var votedAt: Foundation.Date?
            public var voteTitle: Swift.String
            public var votesFor: Swift.Int
            public var votesAgainst: Swift.Int
            public var result: Swift.String?
            public init(
                voteId: Swift.String,
                votedAt: Foundation.Date? = nil,
                voteTitle: Swift.String,
                votesFor: Swift.Int,
                votesAgainst: Swift.Int,
                result: Swift.String? = nil
            ) {
                self.voteId = voteId
                self.votedAt = votedAt
                self.voteTitle = voteTitle
                self.votesFor = votesFor
                self.votesAgainst = votesAgainst
                self.result = result
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case votedAt = "voted_at"
                case voteTitle = "vote_title"
                case votesFor = "votes_for"
                case votesAgainst = "votes_against"
                case result
            }
        }
        public struct ThemePartyPosition: Codable, Hashable, Sendable {
            public var partyShort: Swift.String?
            public var pour: Swift.Int
            public var contre: Swift.Int
            public var abstention: Swift.Int
            public var expressed: Swift.Int
            public var pourRate: Swift.Double
            public init(
                partyShort: Swift.String? = nil,
                pour: Swift.Int,
                contre: Swift.Int,
                abstention: Swift.Int,
                expressed: Swift.Int,
                pourRate: Swift.Double
            ) {
                self.partyShort = partyShort
                self.pour = pour
                self.contre = contre
                self.abstention = abstention
                self.expressed = expressed
                self.pourRate = pourRate
            }
            public enum CodingKeys: String, CodingKey {
                case partyShort = "party_short"
                case pour
                case contre
                case abstention
                case expressed
                case pourRate = "pour_rate"
            }
        }
        public struct ThemeVoteItem: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var votedAt: Foundation.Date?
            public var voteTitle: Swift.String
            public var result: Swift.String?
            public var summaryPlain: Swift.String?
            public var summaryBasis: Swift.String?
            public init(
                voteId: Swift.String,
                votedAt: Foundation.Date? = nil,
                voteTitle: Swift.String,
                result: Swift.String? = nil,
                summaryPlain: Swift.String? = nil,
                summaryBasis: Swift.String? = nil
            ) {
                self.voteId = voteId
                self.votedAt = votedAt
                self.voteTitle = voteTitle
                self.result = result
                self.summaryPlain = summaryPlain
                self.summaryBasis = summaryBasis
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case votedAt = "voted_at"
                case voteTitle = "vote_title"
                case result
                case summaryPlain = "summary_plain"
                case summaryBasis = "summary_basis"
            }
        }
        public struct ValidationError: Codable, Hashable, Sendable {
            public struct LocPayloadPayload: Codable, Hashable, Sendable {
                public var value1: Swift.String?
                public var value2: Swift.Int?
                public init(
                    value1: Swift.String? = nil,
                    value2: Swift.Int? = nil
                ) {
                    self.value1 = value1
                    self.value2 = value2
                }
                public init(from decoder: any Swift.Decoder) throws {
                    var errors: [any Swift.Error] = []
                    do {
                        self.value1 = try decoder.decodeFromSingleValueContainer()
                    } catch {
                        errors.append(error)
                    }
                    do {
                        self.value2 = try decoder.decodeFromSingleValueContainer()
                    } catch {
                        errors.append(error)
                    }
                    try Swift.DecodingError.verifyAtLeastOneSchemaIsNotNil(
                        [
                            self.value1,
                            self.value2
                        ],
                        type: Self.self,
                        codingPath: decoder.codingPath,
                        errors: errors
                    )
                }
                public func encode(to encoder: any Swift.Encoder) throws {
                    try encoder.encodeFirstNonNilValueToSingleValueContainer([
                        self.value1,
                        self.value2
                    ])
                }
            }
            public typealias LocPayload = [Components.Schemas.ValidationError.LocPayloadPayload]
            public var loc: Components.Schemas.ValidationError.LocPayload
            public var msg: Swift.String
            public var _type: Swift.String
            public var input: OpenAPIRuntime.OpenAPIValueContainer?
            public var ctx: OpenAPIRuntime.OpenAPIObjectContainer?
            public init(
                loc: Components.Schemas.ValidationError.LocPayload,
                msg: Swift.String,
                _type: Swift.String,
                input: OpenAPIRuntime.OpenAPIValueContainer? = nil,
                ctx: OpenAPIRuntime.OpenAPIObjectContainer? = nil
            ) {
                self.loc = loc
                self.msg = msg
                self._type = _type
                self.input = input
                self.ctx = ctx
            }
            public enum CodingKeys: String, CodingKey {
                case loc
                case msg
                case _type = "type"
                case input
                case ctx
            }
        }
        public struct VerifyRequest: Codable, Hashable, Sendable {
            public var claim: Swift.String
            public init(claim: Swift.String) {
                self.claim = claim
            }
            public enum CodingKeys: String, CodingKey {
                case claim
            }
        }
        public struct VerifyResponse: Codable, Hashable, Sendable {
            public var id: Swift.String
            public var claim: Swift.String
            @frozen public enum VerdictPayload: String, Codable, Hashable, Sendable, CaseIterable {
                case vrai = "vrai"
                case faux = "faux"
                case trompeur = "trompeur"
                case inverifiable = "inverifiable"
            }
            public var verdict: Components.Schemas.VerifyResponse.VerdictPayload
            public var explanation: Swift.String
            public var deputy: Components.Schemas.DeputyRef?
            public var citations: [Components.Schemas.CitationItem]
            @frozen public enum ConfidencePayload: String, Codable, Hashable, Sendable, CaseIterable {
                case élevé = "ÉLEVÉ"
                case moyen = "MOYEN"
                case faible = "FAIBLE"
            }
            public var confidence: Components.Schemas.VerifyResponse.ConfidencePayload
            public var dataHorizon: Swift.String?
            public var verifiedAt: Swift.String
            public var shareUrl: Swift.String
            public init(
                id: Swift.String,
                claim: Swift.String,
                verdict: Components.Schemas.VerifyResponse.VerdictPayload,
                explanation: Swift.String,
                deputy: Components.Schemas.DeputyRef? = nil,
                citations: [Components.Schemas.CitationItem],
                confidence: Components.Schemas.VerifyResponse.ConfidencePayload,
                dataHorizon: Swift.String? = nil,
                verifiedAt: Swift.String,
                shareUrl: Swift.String
            ) {
                self.id = id
                self.claim = claim
                self.verdict = verdict
                self.explanation = explanation
                self.deputy = deputy
                self.citations = citations
                self.confidence = confidence
                self.dataHorizon = dataHorizon
                self.verifiedAt = verifiedAt
                self.shareUrl = shareUrl
            }
            public enum CodingKeys: String, CodingKey {
                case id
                case claim
                case verdict
                case explanation
                case deputy
                case citations
                case confidence
                case dataHorizon = "data_horizon"
                case verifiedAt = "verified_at"
                case shareUrl = "share_url"
            }
        }
        public struct VoteDetail: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var votedAt: Foundation.Date?
            public var voteTitle: Swift.String
            public var result: Swift.String?
            public var votesFor: Swift.Int?
            public var votesAgainst: Swift.Int?
            public var abstentions: Swift.Int?
            public var totalVoters: Swift.Int?
            public var summaryPlain: Swift.String?
            public var summaryBasis: Swift.String?
            public var theme: Swift.String?
            public var dossierId: Swift.String?
            public var dossier: Components.Schemas.VoteDossierRef?
            public var voteType: Swift.String?
            public var anUrl: Swift.String?
            public var ingestedAt: Foundation.Date?
            public var pctPour: Swift.Double?
            public var pctContre: Swift.Double?
            public var pctAbstention: Swift.Double?
            public var majorityRequired: Swift.Int?
            public var participation: Components.Schemas.VoteParticipation?
            public var positions: [Components.Schemas.VotePosition]?
            public init(
                voteId: Swift.String,
                votedAt: Foundation.Date? = nil,
                voteTitle: Swift.String,
                result: Swift.String? = nil,
                votesFor: Swift.Int? = nil,
                votesAgainst: Swift.Int? = nil,
                abstentions: Swift.Int? = nil,
                totalVoters: Swift.Int? = nil,
                summaryPlain: Swift.String? = nil,
                summaryBasis: Swift.String? = nil,
                theme: Swift.String? = nil,
                dossierId: Swift.String? = nil,
                dossier: Components.Schemas.VoteDossierRef? = nil,
                voteType: Swift.String? = nil,
                anUrl: Swift.String? = nil,
                ingestedAt: Foundation.Date? = nil,
                pctPour: Swift.Double? = nil,
                pctContre: Swift.Double? = nil,
                pctAbstention: Swift.Double? = nil,
                majorityRequired: Swift.Int? = nil,
                participation: Components.Schemas.VoteParticipation? = nil,
                positions: [Components.Schemas.VotePosition]? = nil
            ) {
                self.voteId = voteId
                self.votedAt = votedAt
                self.voteTitle = voteTitle
                self.result = result
                self.votesFor = votesFor
                self.votesAgainst = votesAgainst
                self.abstentions = abstentions
                self.totalVoters = totalVoters
                self.summaryPlain = summaryPlain
                self.summaryBasis = summaryBasis
                self.theme = theme
                self.dossierId = dossierId
                self.dossier = dossier
                self.voteType = voteType
                self.anUrl = anUrl
                self.ingestedAt = ingestedAt
                self.pctPour = pctPour
                self.pctContre = pctContre
                self.pctAbstention = pctAbstention
                self.majorityRequired = majorityRequired
                self.participation = participation
                self.positions = positions
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case votedAt = "voted_at"
                case voteTitle = "vote_title"
                case result
                case votesFor = "votes_for"
                case votesAgainst = "votes_against"
                case abstentions
                case totalVoters = "total_voters"
                case summaryPlain = "summary_plain"
                case summaryBasis = "summary_basis"
                case theme
                case dossierId = "dossier_id"
                case dossier
                case voteType = "vote_type"
                case anUrl = "an_url"
                case ingestedAt = "ingested_at"
                case pctPour = "pct_pour"
                case pctContre = "pct_contre"
                case pctAbstention = "pct_abstention"
                case majorityRequired = "majority_required"
                case participation
                case positions
            }
        }
        public struct VoteDossierRef: Codable, Hashable, Sendable {
            public var dossierUid: Swift.String
            public var titre: Swift.String?
            public var status: Swift.String?
            public var loisUrl: Swift.String?
            public init(
                dossierUid: Swift.String,
                titre: Swift.String? = nil,
                status: Swift.String? = nil,
                loisUrl: Swift.String? = nil
            ) {
                self.dossierUid = dossierUid
                self.titre = titre
                self.status = status
                self.loisUrl = loisUrl
            }
            public enum CodingKeys: String, CodingKey {
                case dossierUid = "dossier_uid"
                case titre
                case status
                case loisUrl = "lois_url"
            }
        }
        public struct VoteGroupParticipation: Codable, Hashable, Sendable {
            public var partyShort: Swift.String?
            public var participants: Swift.Int
            public var members: Swift.Int
            public var rate: Swift.Double
            public init(
                partyShort: Swift.String? = nil,
                participants: Swift.Int,
                members: Swift.Int,
                rate: Swift.Double
            ) {
                self.partyShort = partyShort
                self.participants = participants
                self.members = members
                self.rate = rate
            }
            public enum CodingKeys: String, CodingKey {
                case partyShort = "party_short"
                case participants
                case members
                case rate
            }
        }
        public struct VoteListResponse: Codable, Hashable, Sendable {
            public var total: Swift.Int
            public var limit: Swift.Int
            public var offset: Swift.Int
            public var items: [Components.Schemas.VoteSummary]
            public var nextCursor: Swift.String?
            public init(
                total: Swift.Int,
                limit: Swift.Int,
                offset: Swift.Int,
                items: [Components.Schemas.VoteSummary],
                nextCursor: Swift.String? = nil
            ) {
                self.total = total
                self.limit = limit
                self.offset = offset
                self.items = items
                self.nextCursor = nextCursor
            }
            public enum CodingKeys: String, CodingKey {
                case total
                case limit
                case offset
                case items
                case nextCursor = "next_cursor"
            }
        }
        public struct VoteParticipation: Codable, Hashable, Sendable {
            public var participants: Swift.Int
            public var nonVoting: Swift.Int
            public var seats: Swift.Int
            public var rate: Swift.Double
            public var typicalRate: Swift.Double?
            public var comparison: Swift.String?
            public var groups: [Components.Schemas.VoteGroupParticipation]?
            public init(
                participants: Swift.Int,
                nonVoting: Swift.Int,
                seats: Swift.Int,
                rate: Swift.Double,
                typicalRate: Swift.Double? = nil,
                comparison: Swift.String? = nil,
                groups: [Components.Schemas.VoteGroupParticipation]? = nil
            ) {
                self.participants = participants
                self.nonVoting = nonVoting
                self.seats = seats
                self.rate = rate
                self.typicalRate = typicalRate
                self.comparison = comparison
                self.groups = groups
            }
            public enum CodingKeys: String, CodingKey {
                case participants
                case nonVoting = "non_voting"
                case seats
                case rate
                case typicalRate = "typical_rate"
                case comparison
                case groups
            }
        }
        public struct VotePosition: Codable, Hashable, Sendable {
            public var deputyId: Swift.String
            public var fullName: Swift.String
            public var partyShort: Swift.String?
            public var position: Swift.String
            public init(
                deputyId: Swift.String,
                fullName: Swift.String,
                partyShort: Swift.String? = nil,
                position: Swift.String
            ) {
                self.deputyId = deputyId
                self.fullName = fullName
                self.partyShort = partyShort
                self.position = position
            }
            public enum CodingKeys: String, CodingKey {
                case deputyId = "deputy_id"
                case fullName = "full_name"
                case partyShort = "party_short"
                case position
            }
        }
        public struct VoteSummary: Codable, Hashable, Sendable {
            public var voteId: Swift.String
            public var votedAt: Foundation.Date?
            public var voteTitle: Swift.String
            public var result: Swift.String?
            public var votesFor: Swift.Int?
            public var votesAgainst: Swift.Int?
            public var abstentions: Swift.Int?
            public var totalVoters: Swift.Int?
            public var summaryPlain: Swift.String?
            public var summaryBasis: Swift.String?
            public var theme: Swift.String?
            public var dossierId: Swift.String?
            public var dossier: Components.Schemas.VoteDossierRef?
            public init(
                voteId: Swift.String,
                votedAt: Foundation.Date? = nil,
                voteTitle: Swift.String,
                result: Swift.String? = nil,
                votesFor: Swift.Int? = nil,
                votesAgainst: Swift.Int? = nil,
                abstentions: Swift.Int? = nil,
                totalVoters: Swift.Int? = nil,
                summaryPlain: Swift.String? = nil,
                summaryBasis: Swift.String? = nil,
                theme: Swift.String? = nil,
                dossierId: Swift.String? = nil,
                dossier: Components.Schemas.VoteDossierRef? = nil
            ) {
                self.voteId = voteId
                self.votedAt = votedAt
                self.voteTitle = voteTitle
                self.result = result
                self.votesFor = votesFor
                self.votesAgainst = votesAgainst
                self.abstentions = abstentions
                self.totalVoters = totalVoters
                self.summaryPlain = summaryPlain
                self.summaryBasis = summaryBasis
                self.theme = theme
                self.dossierId = dossierId
                self.dossier = dossier
            }
            public enum CodingKeys: String, CodingKey {
                case voteId = "vote_id"
                case votedAt = "voted_at"
                case voteTitle = "vote_title"
                case result
                case votesFor = "votes_for"
                case votesAgainst = "votes_against"
                case abstentions
                case totalVoters = "total_voters"
                case summaryPlain = "summary_plain"
                case summaryBasis = "summary_basis"
                case theme
                case dossierId = "dossier_id"
                case dossier
            }
        }
    }
}
