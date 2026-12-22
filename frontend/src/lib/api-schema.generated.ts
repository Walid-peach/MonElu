export interface paths {
    "/account/bookmarks": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listBookmarks"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/account/bookmarks/{vote_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put: operations["addBookmark"];
        post?: never;
        delete: operations["removeBookmark"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/account/export": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["exportMyData"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/account/follows/deputies": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listFollowedDeputies"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/account/follows/deputies/{deputy_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put: operations["followDeputy"];
        post?: never;
        delete: operations["unfollowDeputy"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/account/follows/themes": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listFollowedThemes"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/account/follows/themes/{slug}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put: operations["followTheme"];
        post?: never;
        delete: operations["unfollowTheme"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/account/me": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getMyProfile"];
        put?: never;
        post: operations["createMyProfile"];
        delete: operations["deleteMyAccount"];
        options?: never;
        head?: never;
        patch: operations["updateMyProfile"];
        trace?: never;
    };
    "/account/preferences": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getPreferences"];
        put?: never;
        post?: never;
        delete: operations["deletePreferences"];
        options?: never;
        head?: never;
        patch: operations["updatePreferences"];
        trace?: never;
    };
    "/agenda": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getAgenda"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/app/config": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getAppConfig"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/circonscriptions/abroad": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listAbroadCirconscriptions"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/circonscriptions/locate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["locateCirconscription"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/departments/{code}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getDepartment"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/deputies/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listDeputies"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/deputies/{deputy_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getDeputy"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/deputies/{deputy_id}/alignment": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getAlignment"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/deputies/{deputy_id}/dissident-votes": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getDissidentVotes"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/deputies/{deputy_id}/diverging-votes": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getDivergingVotes"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/deputies/{deputy_id}/scorecard": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getScorecard"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/deputies/{deputy_id}/votes": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getDeputyVotes"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/deputies/{deputy_id}/votes.csv": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["exportDeputyVotesCsv"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/deputies/scorecard.csv": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["exportScorecardsCsv"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/deputies/scorecards": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listScorecards"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/deputies/stats": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getDeputyStats"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/election/2027": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getElection2027"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/feed": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getFeed"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/feed/week": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getFeedWeek"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/feedback/chat": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["submitChatFeedback"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/feedback/report": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["submitErrorReport"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/groups": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listGroups"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/groups/{slug}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getGroup"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["health"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/health/freshness": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["healthFreshness"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/install-events": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["recordInstallEvent"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/keys/usage": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getKeyUsage"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/lois": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listLois"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/lois/{dossier_uid}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getLoi"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/lois/{dossier_uid}/amendements": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listLoiAmendements"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/quiz/match": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["match"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/quiz/questions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getQuestions"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/quiz/share": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["shareResult"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/quiz/share/{share_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getQuizShare"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/quiz/weekly": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getWeekly"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/search/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["search"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/search/share": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["shareAnswer"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/search/share/{share_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getChatShare"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/themes/{slug}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getTheme"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/verify/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["verify"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/verify/{verification_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getVerification"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/votes/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["listVotes"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/votes/{vote_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["getVote"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/votes/{vote_id}/positions.csv": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["exportVotePositionsCsv"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/votes/latest": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["latestVotes"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        AbroadSeat: {
            circonscription: number;
            department_code: string;
            department_name: string;
            deputy?: components["schemas"]["DeputySummary"] | null;
            label: string;
            region: string;
            vacant: boolean;
        };
        AccountBookmark: {
            bookmarked_at?: string | null;
            result?: string | null;
            vote_id?: string | null;
            vote_title?: string | null;
            voted_at?: string | null;
        };
        AccountExport: {
            bookmarks: components["schemas"]["AccountExportBookmark"][];
            exported_at?: string | null;
            followed_deputies: components["schemas"]["AccountExportFollowedDeputy"][];
            followed_themes: components["schemas"]["AccountExportFollowedTheme"][];
            notification_preferences?: components["schemas"]["AccountExportNotificationPreferences"] | null;
            profile?: components["schemas"]["AccountExportProfile"] | null;
        };
        AccountExportBookmark: {
            created_at?: string | null;
            vote_id?: string | null;
        };
        AccountExportFollowedDeputy: {
            created_at?: string | null;
            deputy_id?: string | null;
        };
        AccountExportFollowedTheme: {
            created_at?: string | null;
            theme_slug?: string | null;
        };
        AccountExportNotificationPreferences: {
            followed_deputy_votes?: boolean | null;
            followed_theme_votes?: boolean | null;
            updated_at?: string | null;
            weekly_digest?: boolean | null;
        };
        AccountExportProfile: {
            auth_user_id?: string | null;
            circonscription?: string | null;
            created_at?: string | null;
            department_code?: string | null;
            display_name?: string | null;
            id?: string | null;
            preferred_language?: string | null;
            updated_at?: string | null;
        };
        AccountFollowedDeputy: {
            circonscription?: string | null;
            department?: string | null;
            deputy_id?: string | null;
            followed_at?: string | null;
            full_name?: string | null;
            party?: string | null;
            party_short?: string | null;
            photo_url?: string | null;
        };
        AccountFollowedTheme: {
            followed_at?: string | null;
            name?: string | null;
            slug?: string | null;
        };
        AccountNotificationPreferences: {
            followed_deputy_votes?: boolean | null;
            followed_theme_votes?: boolean | null;
            updated_at?: string | null;
            weekly_digest?: boolean | null;
        };
        AccountProfile: {
            circonscription?: string | null;
            created_at?: string | null;
            department_code?: string | null;
            display_name?: string | null;
            id?: string | null;
            preferred_language?: string | null;
            updated_at?: string | null;
        };
        AgendaDay: {
            items: components["schemas"]["AgendaItem"][];
            sitting_date: string;
        };
        AgendaItem: {
            dossier_id?: string | null;
            dossier_title?: string | null;
            dossier_url?: string | null;
            lois_url?: string | null;
            objet?: string | null;
            point_type?: string | null;
            point_uid: string;
            result?: string | null;
            sitting_end?: string | null;
            sitting_start: string;
            summary_plain?: string | null;
            theme?: string | null;
            vote_id?: string | null;
        };
        AgendaResponse: {
            days: components["schemas"]["AgendaDay"][];
            from_date: string;
            to_date: string;
        };
        ApiKeyUsageDay: {
            day: string;
            endpoint: string;
            request_count: number;
        };
        ApiKeyUsageResponse: {
            items: components["schemas"]["ApiKeyUsageDay"][];
            label: string;
            rate_limit_multiplier: number;
        };
        AppCaveat: {
            id: string;
            text: string;
        };
        AppConfig: {
            caveats: components["schemas"]["AppCaveat"][];
            data_horizon: string;
            election?: components["schemas"]["AppElection"] | null;
            features: components["schemas"]["AppFeatures"];
            min_ios_version: string;
            site_url?: string | null;
        };
        AppElection: {
            first_round_date?: string | null;
            first_round_label: string;
            registration_deadline?: string | null;
            second_round_date?: string | null;
        };
        AppFeatures: {
            chat: boolean;
            verify: boolean;
        };
        ChatFeedbackRequest: {
            answer: string;
            question: string;
            sources?: components["schemas"]["ShareSourceItem"][] | null;
            vote: string;
        };
        CitationItem: {
            deputy_position?: string | null;
            result?: string | null;
            title: string;
            vote_id: string;
            voted_at: string;
        };
        DepartmentDeputy: {
            circonscription?: string | null;
            department?: string | null;
            deputy_id: string;
            dissident_rate?: number | null;
            full_name: string;
            party?: string | null;
            party_alignment_rate?: number | null;
            party_short?: string | null;
            photo_url?: string | null;
            presence_rate?: number | null;
            solennel_participation_rate?: number | null;
        };
        DepartmentDetail: {
            avg_presence_rate?: number | null;
            code: string;
            deputies: components["schemas"]["DepartmentDeputy"][];
            deputy_count: number;
            most_dissident?: components["schemas"]["DepartmentDeputy"] | null;
            name: string;
            party_distribution: components["schemas"]["DepartmentPartyCount"][];
            split_votes: components["schemas"]["DepartmentSplitVote"][];
        };
        DepartmentPartyCount: {
            count: number;
            party?: string | null;
        };
        DepartmentSplitVote: {
            abstention: number;
            contre: number;
            pour: number;
            result?: string | null;
            vote_id: string;
            vote_title: string;
            voted_at?: string | null;
        };
        DeputyAlignment: {
            aligned_votes: number;
            deputy_id: string;
            dissident_rate: number;
            dissident_votes: number;
            full_name: string;
            party?: string | null;
            party_alignment_rate: number;
            total_votes: number;
            updated_at?: string | null;
        };
        DeputyDetail: {
            circonscription?: string | null;
            department?: string | null;
            deputy_id: string;
            first_name: string;
            full_name: string;
            ingested_at?: string | null;
            last_name: string;
            mandate_end?: string | null;
            mandate_start?: string | null;
            party?: string | null;
            party_short?: string | null;
            photo_url?: string | null;
        };
        DeputyDissidentVotesResponse: {
            deputy_id: string;
            items: components["schemas"]["DissidentVoteItem"][];
            total: number;
        };
        DeputyDivergingVotesResponse: {
            deputy_a_id: string;
            deputy_b_id: string;
            items: components["schemas"]["DivergingVoteItem"][];
            total: number;
        };
        DeputyListItem: {
            circonscription?: string | null;
            department?: string | null;
            deputy_id: string;
            full_name: string;
            last_name?: string | null;
            party?: string | null;
            party_short?: string | null;
            photo_url?: string | null;
        };
        DeputyListResponse: {
            items: components["schemas"]["DeputyListItem"][];
            limit: number;
            offset: number;
            total: number;
        };
        DeputyRef: {
            deputy_id: string;
            name: string;
            party?: string | null;
        };
        DeputyScorecard: {
            abstention_pct: number;
            abstentions: number;
            deputy_id: string;
            eligible_solennels: number;
            eligible_voting_days: number;
            full_name: string;
            presence_rate: number;
            present_votes: number;
            solennel_participation_rate: number;
            solennels_cast: number;
            total_votes: number;
            votes_against: number;
            votes_for: number;
            votes_for_pct: number;
            voting_days_present: number;
            voting_days_rate: number;
        };
        DeputyScorecardListResponse: {
            items: components["schemas"]["DeputyScorecardRow"][];
            total: number;
        };
        DeputyScorecardRow: {
            abstention_pct: number;
            abstentions: number;
            department?: string | null;
            deputy_id: string;
            eligible_solennels: number;
            eligible_voting_days: number;
            full_name: string;
            party?: string | null;
            party_short?: string | null;
            presence_rate: number;
            present_votes: number;
            solennel_participation_rate: number;
            solennels_cast: number;
            total_votes: number;
            votes_against: number;
            votes_for: number;
            votes_for_pct: number;
            voting_days_present: number;
            voting_days_rate: number;
        };
        DeputyStats: {
            avg_abstention_pct?: number | null;
            avg_presence_rate?: number | null;
            avg_solennel_participation_rate?: number | null;
            avg_votes_for_pct?: number | null;
            avg_voting_days_rate?: number | null;
        };
        DeputySummary: {
            circonscription?: string | null;
            department?: string | null;
            deputy_id: string;
            full_name: string;
            party?: string | null;
            party_short?: string | null;
            photo_url?: string | null;
        };
        DeputyVoteItem: {
            position: string;
            result?: string | null;
            scrutin_kind?: string | null;
            summary_basis?: string | null;
            summary_plain?: string | null;
            vote_id: string;
            vote_title: string;
            voted_at?: string | null;
        };
        DeputyVotesResponse: {
            deputy_id: string;
            items: components["schemas"]["DeputyVoteItem"][];
            total: number;
        };
        DissidentVoteItem: {
            majority_position: string;
            position: string;
            result?: string | null;
            vote_id: string;
            vote_title: string;
            voted_at?: string | null;
        };
        DivergingVoteItem: {
            position_a: string;
            position_b: string;
            result?: string | null;
            summary_basis?: string | null;
            summary_plain?: string | null;
            vote_id: string;
            vote_title: string;
            voted_at?: string | null;
        };
        Election2027Response: {
            grid: components["schemas"]["ElectionGridRow"][];
            key_votes: components["schemas"]["ElectionKeyVote"][];
            legislature: components["schemas"]["ElectionLegislatureFigures"];
        };
        ElectionGridCell: {
            abstention: number;
            contre: number;
            position?: string | null;
            pour: number;
            vote_id: string;
        };
        ElectionGridRow: {
            cells: components["schemas"]["ElectionGridCell"][];
            label: string;
            party_short?: string | null;
            seats: number;
            slug?: string | null;
        };
        ElectionKeyVote: {
            abstentions: number;
            kind: string;
            margin: number;
            official_url?: string | null;
            result?: string | null;
            title: string;
            vote_id: string;
            voted_at?: string | null;
            votes_against: number;
            votes_for: number;
        };
        ElectionLegislatureFigures: {
            adopted_texts: number;
            censure_motions: number;
            coverage_start: string;
            median_presence_rate?: number | null;
            scrutins: number;
        };
        ErrorReportRequest: {
            email?: string | null;
            entity_id?: string | null;
            entity_label?: string | null;
            entity_type: string;
            message: string;
            page_url?: string | null;
        };
        FeedbackResponse: {
            status: string;
        };
        FeedItem: {
            agenda?: components["schemas"]["AgendaItem"] | null;
            rollup?: components["schemas"]["FeedRollup"] | null;
            scrutin?: components["schemas"]["FeedScrutin"] | null;
            type: string;
        };
        FeedPosition: {
            deputy_id: string;
            position: string;
        };
        FeedResponse: {
            deputy_id?: string | null;
            deputy_ids?: string[] | null;
            items: components["schemas"]["FeedItem"][];
            latest_by_theme?: components["schemas"]["FeedThemeLatest"][] | null;
            no_sitting: boolean;
            requested_week_start: string;
            tab: string;
            themes: string[];
            week_end: string;
            week_start: string;
        };
        FeedRollup: {
            amendement: number;
            article: number;
            autre: number;
            deputy_id?: string | null;
            non_votant: number;
            total: number;
        };
        FeedScrutin: {
            abstentions?: number | null;
            an_url: string;
            closest: boolean;
            deputy_position?: string | null;
            dossier_id?: string | null;
            lois_url?: string | null;
            margin?: number | null;
            positions?: components["schemas"]["FeedPosition"][] | null;
            result?: string | null;
            scrutin_kind: string;
            summary_basis?: string | null;
            summary_plain?: string | null;
            theme?: string | null;
            theme_slug?: string | null;
            title: string;
            vote_id: string;
            voted_at?: string | null;
            votes_against?: number | null;
            votes_for?: number | null;
        };
        FeedThemeLatest: {
            theme_slug: string;
            voted_at: string;
        };
        FeedWeekDeputy: {
            abstention: number;
            cast: number;
            contre: number;
            non_votant: number;
            pour: number;
        };
        FeedWeekDeputyEntry: {
            abstention: number;
            cast: number;
            contre: number;
            deputy_id: string;
            non_votant: number;
            pour: number;
        };
        FeedWeekResponse: {
            deputies?: components["schemas"]["FeedWeekDeputyEntry"][] | null;
            deputy?: components["schemas"]["FeedWeekDeputy"] | null;
            deputy_id?: string | null;
            deputy_ids?: string[] | null;
            laws_adopted: number;
            laws_rejected: number;
            motions_adopted: number;
            motions_rejected: number;
            next_agenda?: components["schemas"]["AgendaItem"] | null;
            no_sitting: boolean;
            requested_week_start: string;
            scrutins: number;
            week_end: string;
            week_start: string;
        };
        GroupDetail: {
            avg_dissident_rate?: number | null;
            avg_presence_rate?: number | null;
            divided_votes?: components["schemas"]["GroupVoteBreakdown"][] | null;
            member_count: number;
            members: components["schemas"]["GroupMember"][];
            most_dissident_members?: components["schemas"]["GroupMember"][] | null;
            name: string;
            recent_scrutins?: components["schemas"]["GroupVoteBreakdown"][] | null;
            seat_rank?: number | null;
            slug: string;
        };
        GroupListResponse: {
            items: components["schemas"]["GroupSummary"][];
        };
        GroupMember: {
            circonscription?: string | null;
            department?: string | null;
            deputy_id: string;
            dissident_rate?: number | null;
            full_name: string;
            party?: string | null;
            party_short?: string | null;
            photo_url?: string | null;
            presence_rate?: number | null;
        };
        GroupSummary: {
            name: string;
            party_short?: string | null;
            seat_count: number;
            slug: string;
        };
        GroupVoteBreakdown: {
            abstention: number;
            contre: number;
            majority_position: string;
            pour: number;
            result?: string | null;
            vote_id: string;
            vote_title: string;
            voted_at?: string | null;
        };
        HTTPValidationError: {
            detail?: components["schemas"]["ValidationError"][] | null;
        };
        InstallEventRequest: {
            event: "install_section_tap" | "menu_entry_tap" | "install_prompt_available" | "install_prompt_shown" | "install_prompt_accepted" | "install_prompt_dismissed" | "app_installed" | "app_store_badge_tap" | "standalone_visit";
            platform: "android" | "ios" | "other";
        };
        InstallEventResponse: {
            status: string;
        };
        LocateRequest: {
            lat: number;
            lon: number;
        };
        LocateResponse: {
            seats: components["schemas"]["Seat"][];
            uncertain: boolean;
        };
        LoiActe: {
            acte_uid: string;
            amendement_count: number;
            article_count: number;
            code_acte: string;
            date_acte?: string | null;
            depth: number;
            libelle?: string | null;
            ordinal: number;
            parent_uid?: string | null;
            scrutins: components["schemas"]["LoiScrutin"][];
            statut_label?: string | null;
        };
        LoiAmendementScrutin: {
            abstentions?: number | null;
            acte_uid?: string | null;
            result?: string | null;
            scrutin_kind?: string | null;
            total_voters?: number | null;
            vote_id: string;
            vote_title?: string | null;
            voted_at?: string | null;
            votes_against?: number | null;
            votes_for?: number | null;
        };
        LoiAmendementsResponse: {
            acte_uid?: string | null;
            dossier_uid: string;
            items: components["schemas"]["LoiAmendementScrutin"][];
            limit: number;
            offset: number;
            total: number;
        };
        LoiDetail: {
            amendement_count: number;
            an_dossier_url?: string | null;
            article_count: number;
            current_stage?: string | null;
            dossier_uid: string;
            first_scrutin_at?: string | null;
            initiateur?: string | null;
            parcours: components["schemas"]["LoiActe"][];
            parcours_end?: string | null;
            parcours_predates_coverage?: boolean | null;
            parcours_start?: string | null;
            procedure_label?: string | null;
            scrutin_coverage_start?: string | null;
            status?: string | null;
            status_label?: string | null;
            titre?: string | null;
            unattached_collapsed_count: number;
            unattached_scrutins: components["schemas"]["LoiScrutin"][];
        };
        LoiListItem: {
            current_stage?: string | null;
            dossier_uid: string;
            headline_scrutin_count?: number | null;
            last_scrutin_at?: string | null;
            lois_url?: string | null;
            parcours_end?: string | null;
            parcours_start?: string | null;
            scrutin_count?: number | null;
            status?: string | null;
            status_label?: string | null;
            theme?: string | null;
            titre?: string | null;
        };
        LoiListResponse: {
            items: components["schemas"]["LoiListItem"][];
            limit: number;
            offset: number;
            total: number;
        };
        LoiScrutin: {
            abstentions?: number | null;
            result?: string | null;
            scrutin_kind?: string | null;
            summary_basis?: string | null;
            summary_plain?: string | null;
            theme?: string | null;
            total_voters?: number | null;
            vote_id: string;
            vote_title?: string | null;
            voted_at?: string | null;
            votes_against?: number | null;
            votes_for?: number | null;
        };
        NotificationPreferencesUpdate: {
            followed_deputy_votes?: boolean | null;
            followed_theme_votes?: boolean | null;
            weekly_digest?: boolean | null;
        };
        ProfileFields: {
            circonscription?: string | null;
            department_code?: string | null;
            display_name?: string | null;
            preferred_language?: ("fr" | "en") | null;
        };
        QuizAnswer: {
            position: "pour" | "contre" | "abstention";
            vote_id: string;
        };
        QuizDepartmentResult: {
            code: string;
            deputies: components["schemas"]["QuizDeputyMatch"][];
            name: string;
        };
        QuizDeputyMatch: {
            agreement_pct?: number | null;
            compared: number;
            department?: string | null;
            deputy_id: string;
            detail?: components["schemas"]["QuizVoteDetail"][] | null;
            full_name?: string | null;
            matches: number;
            party?: string | null;
            party_short?: string | null;
            photo_url?: string | null;
        };
        QuizGroupAlignment: {
            agreement_pct: number;
            compared: number;
            deputy_count: number;
            matches: number;
            party: string;
            party_short?: string | null;
        };
        QuizMatchRequest: {
            answers: components["schemas"]["QuizAnswer"][];
            department?: string | null;
            focus_deputy_id?: string | null;
        };
        QuizMatchResponse: {
            answered: number;
            eligible_deputies: number;
            focus?: components["schemas"]["QuizDeputyMatch"] | null;
            groups: components["schemas"]["QuizGroupAlignment"][];
            my_department?: components["schemas"]["QuizDepartmentResult"] | null;
            opposite?: components["schemas"]["QuizDeputyMatch"] | null;
            themes?: components["schemas"]["QuizThemeSummary"] | null;
            top_matches: components["schemas"]["QuizDeputyMatch"][];
            version: string;
        };
        QuizQuestion: {
            abstentions?: number | null;
            context: string;
            question: string;
            result?: string | null;
            theme: string;
            vote_date?: string | null;
            vote_id: string;
            votes_against?: number | null;
            votes_for?: number | null;
        };
        QuizQuestionsResponse: {
            count: number;
            questions: components["schemas"]["QuizQuestion"][];
            version: string;
        };
        QuizShareRequest: {
            answers: components["schemas"]["QuizAnswer"][];
            department?: string | null;
            focus_deputy_id?: string | null;
            include_answers: boolean;
        };
        QuizShareResponse: {
            id: string;
            result: components["schemas"]["QuizShareResult"];
            share_url: string;
            shared_at: string;
        };
        QuizShareResult: {
            answered: number;
            answers?: components["schemas"]["QuizAnswer"][] | null;
            eligible_deputies: number;
            focus?: components["schemas"]["QuizDeputyMatch"] | null;
            groups: components["schemas"]["QuizGroupAlignment"][];
            my_department?: components["schemas"]["QuizDepartmentResult"] | null;
            opposite?: components["schemas"]["QuizDeputyMatch"] | null;
            themes?: components["schemas"]["QuizThemeSummary"] | null;
            top_matches: components["schemas"]["QuizDeputyMatch"][];
            version: string;
        };
        QuizThemeSummary: {
            opposed: string[];
            supported: string[];
        };
        QuizVoteDetail: {
            deputy_position?: ("pour" | "contre" | "abstention") | null;
            vote_id: string;
        };
        QuizWeeklyQuestion: {
            abstentions?: number | null;
            question: string;
            result?: string | null;
            vote_date?: string | null;
            vote_id: string;
            vote_title: string;
            votes_against?: number | null;
            votes_for?: number | null;
        };
        SearchRequest: {
            chunk_type?: ("vote" | "deputy") | null;
            deputy_id?: string | null;
            question: string;
        };
        SearchResponse: {
            answer: string;
            caveat?: string | null;
            chunks_retrieved: number;
            confidence: string;
            data_source: string;
            query_type: string;
            question: string;
            sources: components["schemas"]["SourceItem"][];
            suggested_action?: "verify" | null;
        };
        Seat: {
            circonscription: number;
            department_code: string;
            department_name: string;
            deputy?: components["schemas"]["DeputySummary"] | null;
            label: string;
            vacant: boolean;
        };
        ShareRequest: {
            answer: string;
            caveat?: string | null;
            confidence?: string | null;
            data_source?: string | null;
            question: string;
            sources?: components["schemas"]["ShareSourceItem"][] | null;
        };
        ShareResponse: {
            answer: string;
            caveat?: string | null;
            confidence?: string | null;
            data_source?: string | null;
            id: string;
            question: string;
            share_url: string;
            shared_at: string;
            sources: {
                [key: string]: unknown;
            }[];
        };
        ShareSourceItem: {
            content: string;
            metadata?: {
                [key: string]: unknown;
            } | null;
            similarity?: number | null;
        };
        SourceItem: {
            content: string;
            metadata: {
                [key: string]: unknown;
            };
            similarity: number;
        };
        ThemeDetail: {
            adoption_rate?: number | null;
            limit: number;
            most_divided_vote?: components["schemas"]["ThemeMostDividedVote"] | null;
            name: string;
            offset: number;
            party_positions: components["schemas"]["ThemePartyPosition"][];
            slug: string;
            vote_count: number;
            votes: components["schemas"]["ThemeVoteItem"][];
        };
        ThemeMostDividedVote: {
            result?: string | null;
            vote_id: string;
            vote_title: string;
            voted_at?: string | null;
            votes_against: number;
            votes_for: number;
        };
        ThemePartyPosition: {
            abstention: number;
            contre: number;
            expressed: number;
            party_short?: string | null;
            pour: number;
            pour_rate: number;
        };
        ThemeVoteItem: {
            result?: string | null;
            summary_basis?: string | null;
            summary_plain?: string | null;
            vote_id: string;
            vote_title: string;
            voted_at?: string | null;
        };
        ValidationError: {
            ctx?: Record<string, never> | null;
            input?: unknown | null;
            loc: (string | number)[];
            msg: string;
            type: string;
        };
        VerifyRequest: {
            claim: string;
        };
        VerifyResponse: {
            citations: components["schemas"]["CitationItem"][];
            claim: string;
            confidence: "ÉLEVÉ" | "MOYEN" | "FAIBLE";
            data_horizon?: string | null;
            deputy?: components["schemas"]["DeputyRef"] | null;
            explanation: string;
            id: string;
            share_url: string;
            verdict: "vrai" | "faux" | "trompeur" | "inverifiable";
            verified_at: string;
        };
        VoteDetail: {
            abstentions?: number | null;
            an_url?: string | null;
            dossier?: components["schemas"]["VoteDossierRef"] | null;
            dossier_id?: string | null;
            ingested_at?: string | null;
            majority_required?: number | null;
            participation?: components["schemas"]["VoteParticipation"] | null;
            pct_abstention?: number | null;
            pct_contre?: number | null;
            pct_pour?: number | null;
            positions: components["schemas"]["VotePosition"][];
            result?: string | null;
            summary_basis?: string | null;
            summary_plain?: string | null;
            theme?: string | null;
            total_voters?: number | null;
            vote_id: string;
            vote_title: string;
            vote_type?: string | null;
            voted_at?: string | null;
            votes_against?: number | null;
            votes_for?: number | null;
        };
        VoteDossierRef: {
            dossier_uid: string;
            lois_url?: string | null;
            status?: string | null;
            titre?: string | null;
        };
        VoteGroupParticipation: {
            members: number;
            participants: number;
            party_short?: string | null;
            rate: number;
        };
        VoteListResponse: {
            items: components["schemas"]["VoteSummary"][];
            limit: number;
            next_cursor?: string | null;
            offset: number;
            total: number;
        };
        VoteParticipation: {
            comparison?: string | null;
            groups: components["schemas"]["VoteGroupParticipation"][];
            non_voting: number;
            participants: number;
            rate: number;
            seats: number;
            typical_rate?: number | null;
        };
        VotePosition: {
            deputy_id: string;
            full_name: string;
            party_short?: string | null;
            position: string;
        };
        VoteSummary: {
            abstentions?: number | null;
            dossier?: components["schemas"]["VoteDossierRef"] | null;
            dossier_id?: string | null;
            result?: string | null;
            summary_basis?: string | null;
            summary_plain?: string | null;
            theme?: string | null;
            total_voters?: number | null;
            vote_id: string;
            vote_title: string;
            voted_at?: string | null;
            votes_against?: number | null;
            votes_for?: number | null;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    listBookmarks: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountBookmark"][];
                };
            };
        };
    };
    addBookmark: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                vote_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    removeBookmark: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                vote_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    exportMyData: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountExport"];
                };
            };
        };
    };
    listFollowedDeputies: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountFollowedDeputy"][];
                };
            };
        };
    };
    followDeputy: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                deputy_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    unfollowDeputy: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                deputy_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    listFollowedThemes: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountFollowedTheme"][];
                };
            };
        };
    };
    followTheme: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    unfollowTheme: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getMyProfile: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountProfile"];
                };
            };
        };
    };
    createMyProfile: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["ProfileFields"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountProfile"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    deleteMyAccount: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    updateMyProfile: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ProfileFields"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountProfile"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getPreferences: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountNotificationPreferences"];
                };
            };
        };
    };
    deletePreferences: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    updatePreferences: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["NotificationPreferencesUpdate"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AccountNotificationPreferences"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getAgenda: {
        parameters: {
            query?: {
                from?: string;
                to?: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AgendaResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getAppConfig: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AppConfig"];
                };
            };
        };
    };
    listAbroadCirconscriptions: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AbroadSeat"][];
                };
            };
        };
    };
    locateCirconscription: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LocateRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LocateResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getDepartment: {
        parameters: {
            query?: {
                split_votes_limit?: number;
            };
            header?: never;
            path: {
                code: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DepartmentDetail"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    listDeputies: {
        parameters: {
            query?: {
                active?: boolean;
                department?: string;
                limit?: number;
                offset?: number;
                party?: string;
                search?: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeputyListResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getDeputy: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                deputy_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeputyDetail"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getAlignment: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                deputy_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeputyAlignment"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getDissidentVotes: {
        parameters: {
            query?: {
                limit?: number;
            };
            header?: never;
            path: {
                deputy_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeputyDissidentVotesResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getDivergingVotes: {
        parameters: {
            query: {
                limit?: number;
                other_deputy_id: string;
            };
            header?: never;
            path: {
                deputy_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeputyDivergingVotesResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getScorecard: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                deputy_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeputyScorecard"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getDeputyVotes: {
        parameters: {
            query?: {
                limit?: number;
                since?: string;
            };
            header?: never;
            path: {
                deputy_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeputyVotesResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    exportDeputyVotesCsv: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                deputy_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    exportScorecardsCsv: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
        };
    };
    listScorecards: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeputyScorecardListResponse"];
                };
            };
        };
    };
    getDeputyStats: {
        parameters: {
            query?: {
                party?: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeputyStats"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getElection2027: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Election2027Response"];
                };
            };
        };
    };
    getFeed: {
        parameters: {
            query?: {
                deputies?: string[];
                deputy_id?: string;
                tab?: "pour_vous" | "assemblee";
                theme?: string[];
                week?: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeedResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getFeedWeek: {
        parameters: {
            query?: {
                deputies?: string[];
                deputy_id?: string;
                week?: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeedWeekResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    submitChatFeedback: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ChatFeedbackRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeedbackResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    submitErrorReport: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ErrorReportRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeedbackResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    listGroups: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GroupListResponse"];
                };
            };
        };
    };
    getGroup: {
        parameters: {
            query?: {
                dissidents_limit?: number;
                divided_votes_limit?: number;
                recent_scrutins_limit?: number;
            };
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GroupDetail"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    health: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
        };
    };
    healthFreshness: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
        };
    };
    recordInstallEvent: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["InstallEventRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["InstallEventResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getKeyUsage: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiKeyUsageResponse"];
                };
            };
        };
    };
    listLois: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
                status?: string;
                theme?: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoiListResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getLoi: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                dossier_uid: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoiDetail"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    listLoiAmendements: {
        parameters: {
            query?: {
                acte_uid?: string;
                limit?: number;
                offset?: number;
            };
            header?: never;
            path: {
                dossier_uid: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoiAmendementsResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    match: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["QuizMatchRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuizMatchResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getQuestions: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuizQuestionsResponse"];
                };
            };
        };
    };
    shareResult: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["QuizShareRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuizShareResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getQuizShare: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                share_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuizShareResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getWeekly: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuizWeeklyQuestion"];
                };
            };
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    search: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SearchRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SearchResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    shareAnswer: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ShareRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ShareResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getChatShare: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                share_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ShareResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getTheme: {
        parameters: {
            query?: {
                limit?: number;
                offset?: number;
            };
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ThemeDetail"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    verify: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["VerifyRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VerifyResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getVerification: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                verification_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VerifyResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    listVotes: {
        parameters: {
            query?: {
                before?: string;
                kind?: string[];
                limit?: number;
                offset?: number;
                result?: string;
                search?: string;
                theme?: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VoteListResponse"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    getVote: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                vote_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VoteDetail"];
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    exportVotePositionsCsv: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                vote_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    latestVotes: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VoteSummary"][];
                };
            };
        };
    };
}
