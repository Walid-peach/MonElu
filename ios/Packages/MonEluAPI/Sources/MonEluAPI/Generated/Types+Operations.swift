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
public enum Operations {
    public enum ListDeputies {
        public static let id: Swift.String = "listDeputies"
        public struct Input: Sendable, Hashable {
            public struct Query: Sendable, Hashable {
                public var limit: Swift.Int?
                public var offset: Swift.Int?
                public var search: Swift.String?
                public var department: Swift.String?
                public var party: Swift.String?
                public var active: Swift.Bool?
                public init(
                    limit: Swift.Int? = nil,
                    offset: Swift.Int? = nil,
                    search: Swift.String? = nil,
                    department: Swift.String? = nil,
                    party: Swift.String? = nil,
                    active: Swift.Bool? = nil
                ) {
                    self.limit = limit
                    self.offset = offset
                    self.search = search
                    self.department = department
                    self.party = party
                    self.active = active
                }
            }
            public var query: Operations.ListDeputies.Input.Query
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListDeputies.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListDeputies.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ListDeputies.Input.Headers
            public init(
                query: Operations.ListDeputies.Input.Query = .init(),
                headers: Operations.ListDeputies.Input.Headers = .init()
            ) {
                self.query = query
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.DeputyListResponse)
                    public var json: Components.Schemas.DeputyListResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ListDeputies.Output.Ok.Body
                public init(body: Operations.ListDeputies.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ListDeputies.Output.Ok)
            public var ok: Operations.ListDeputies.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ListDeputies.Output.UnprocessableContent.Body
                public init(body: Operations.ListDeputies.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.ListDeputies.Output.UnprocessableContent)
            public var unprocessableContent: Operations.ListDeputies.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetDeputyStats {
        public static let id: Swift.String = "getDeputyStats"
        public struct Input: Sendable, Hashable {
            public struct Query: Sendable, Hashable {
                public var party: Swift.String?
                public init(party: Swift.String? = nil) {
                    self.party = party
                }
            }
            public var query: Operations.GetDeputyStats.Input.Query
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetDeputyStats.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetDeputyStats.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetDeputyStats.Input.Headers
            public init(
                query: Operations.GetDeputyStats.Input.Query = .init(),
                headers: Operations.GetDeputyStats.Input.Headers = .init()
            ) {
                self.query = query
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.DeputyStats)
                    public var json: Components.Schemas.DeputyStats {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetDeputyStats.Output.Ok.Body
                public init(body: Operations.GetDeputyStats.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetDeputyStats.Output.Ok)
            public var ok: Operations.GetDeputyStats.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetDeputyStats.Output.UnprocessableContent.Body
                public init(body: Operations.GetDeputyStats.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetDeputyStats.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetDeputyStats.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum ListScorecards {
        public static let id: Swift.String = "listScorecards"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListScorecards.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListScorecards.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ListScorecards.Input.Headers
            public init(headers: Operations.ListScorecards.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.DeputyScorecardListResponse)
                    public var json: Components.Schemas.DeputyScorecardListResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ListScorecards.Output.Ok.Body
                public init(body: Operations.ListScorecards.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ListScorecards.Output.Ok)
            public var ok: Operations.ListScorecards.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum ExportScorecardsCsv {
        public static let id: Swift.String = "exportScorecardsCsv"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ExportScorecardsCsv.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ExportScorecardsCsv.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ExportScorecardsCsv.Input.Headers
            public init(headers: Operations.ExportScorecardsCsv.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(OpenAPIRuntime.OpenAPIValueContainer)
                    public var json: OpenAPIRuntime.OpenAPIValueContainer {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ExportScorecardsCsv.Output.Ok.Body
                public init(body: Operations.ExportScorecardsCsv.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ExportScorecardsCsv.Output.Ok)
            public var ok: Operations.ExportScorecardsCsv.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetDeputy {
        public static let id: Swift.String = "getDeputy"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var deputyId: Swift.String
                public init(deputyId: Swift.String) {
                    self.deputyId = deputyId
                }
            }
            public var path: Operations.GetDeputy.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetDeputy.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetDeputy.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetDeputy.Input.Headers
            public init(
                path: Operations.GetDeputy.Input.Path,
                headers: Operations.GetDeputy.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.DeputyDetail)
                    public var json: Components.Schemas.DeputyDetail {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetDeputy.Output.Ok.Body
                public init(body: Operations.GetDeputy.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetDeputy.Output.Ok)
            public var ok: Operations.GetDeputy.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetDeputy.Output.UnprocessableContent.Body
                public init(body: Operations.GetDeputy.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetDeputy.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetDeputy.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetDeputyVotes {
        public static let id: Swift.String = "getDeputyVotes"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var deputyId: Swift.String
                public init(deputyId: Swift.String) {
                    self.deputyId = deputyId
                }
            }
            public var path: Operations.GetDeputyVotes.Input.Path
            public struct Query: Sendable, Hashable {
                public var limit: Swift.Int?
                public var since: Foundation.Date?
                public init(
                    limit: Swift.Int? = nil,
                    since: Foundation.Date? = nil
                ) {
                    self.limit = limit
                    self.since = since
                }
            }
            public var query: Operations.GetDeputyVotes.Input.Query
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetDeputyVotes.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetDeputyVotes.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetDeputyVotes.Input.Headers
            public init(
                path: Operations.GetDeputyVotes.Input.Path,
                query: Operations.GetDeputyVotes.Input.Query = .init(),
                headers: Operations.GetDeputyVotes.Input.Headers = .init()
            ) {
                self.path = path
                self.query = query
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.DeputyVotesResponse)
                    public var json: Components.Schemas.DeputyVotesResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetDeputyVotes.Output.Ok.Body
                public init(body: Operations.GetDeputyVotes.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetDeputyVotes.Output.Ok)
            public var ok: Operations.GetDeputyVotes.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetDeputyVotes.Output.UnprocessableContent.Body
                public init(body: Operations.GetDeputyVotes.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetDeputyVotes.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetDeputyVotes.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum ExportDeputyVotesCsv {
        public static let id: Swift.String = "exportDeputyVotesCsv"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var deputyId: Swift.String
                public init(deputyId: Swift.String) {
                    self.deputyId = deputyId
                }
            }
            public var path: Operations.ExportDeputyVotesCsv.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ExportDeputyVotesCsv.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ExportDeputyVotesCsv.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ExportDeputyVotesCsv.Input.Headers
            public init(
                path: Operations.ExportDeputyVotesCsv.Input.Path,
                headers: Operations.ExportDeputyVotesCsv.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(OpenAPIRuntime.OpenAPIValueContainer)
                    public var json: OpenAPIRuntime.OpenAPIValueContainer {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ExportDeputyVotesCsv.Output.Ok.Body
                public init(body: Operations.ExportDeputyVotesCsv.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ExportDeputyVotesCsv.Output.Ok)
            public var ok: Operations.ExportDeputyVotesCsv.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ExportDeputyVotesCsv.Output.UnprocessableContent.Body
                public init(body: Operations.ExportDeputyVotesCsv.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.ExportDeputyVotesCsv.Output.UnprocessableContent)
            public var unprocessableContent: Operations.ExportDeputyVotesCsv.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetScorecard {
        public static let id: Swift.String = "getScorecard"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var deputyId: Swift.String
                public init(deputyId: Swift.String) {
                    self.deputyId = deputyId
                }
            }
            public var path: Operations.GetScorecard.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetScorecard.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetScorecard.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetScorecard.Input.Headers
            public init(
                path: Operations.GetScorecard.Input.Path,
                headers: Operations.GetScorecard.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.DeputyScorecard)
                    public var json: Components.Schemas.DeputyScorecard {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetScorecard.Output.Ok.Body
                public init(body: Operations.GetScorecard.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetScorecard.Output.Ok)
            public var ok: Operations.GetScorecard.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetScorecard.Output.UnprocessableContent.Body
                public init(body: Operations.GetScorecard.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetScorecard.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetScorecard.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetAlignment {
        public static let id: Swift.String = "getAlignment"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var deputyId: Swift.String
                public init(deputyId: Swift.String) {
                    self.deputyId = deputyId
                }
            }
            public var path: Operations.GetAlignment.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetAlignment.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetAlignment.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetAlignment.Input.Headers
            public init(
                path: Operations.GetAlignment.Input.Path,
                headers: Operations.GetAlignment.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.DeputyAlignment)
                    public var json: Components.Schemas.DeputyAlignment {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetAlignment.Output.Ok.Body
                public init(body: Operations.GetAlignment.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetAlignment.Output.Ok)
            public var ok: Operations.GetAlignment.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetAlignment.Output.UnprocessableContent.Body
                public init(body: Operations.GetAlignment.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetAlignment.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetAlignment.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetDissidentVotes {
        public static let id: Swift.String = "getDissidentVotes"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var deputyId: Swift.String
                public init(deputyId: Swift.String) {
                    self.deputyId = deputyId
                }
            }
            public var path: Operations.GetDissidentVotes.Input.Path
            public struct Query: Sendable, Hashable {
                public var limit: Swift.Int?
                public init(limit: Swift.Int? = nil) {
                    self.limit = limit
                }
            }
            public var query: Operations.GetDissidentVotes.Input.Query
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetDissidentVotes.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetDissidentVotes.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetDissidentVotes.Input.Headers
            public init(
                path: Operations.GetDissidentVotes.Input.Path,
                query: Operations.GetDissidentVotes.Input.Query = .init(),
                headers: Operations.GetDissidentVotes.Input.Headers = .init()
            ) {
                self.path = path
                self.query = query
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.DeputyDissidentVotesResponse)
                    public var json: Components.Schemas.DeputyDissidentVotesResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetDissidentVotes.Output.Ok.Body
                public init(body: Operations.GetDissidentVotes.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetDissidentVotes.Output.Ok)
            public var ok: Operations.GetDissidentVotes.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetDissidentVotes.Output.UnprocessableContent.Body
                public init(body: Operations.GetDissidentVotes.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetDissidentVotes.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetDissidentVotes.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetDivergingVotes {
        public static let id: Swift.String = "getDivergingVotes"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var deputyId: Swift.String
                public init(deputyId: Swift.String) {
                    self.deputyId = deputyId
                }
            }
            public var path: Operations.GetDivergingVotes.Input.Path
            public struct Query: Sendable, Hashable {
                public var otherDeputyId: Swift.String
                public var limit: Swift.Int?
                public init(
                    otherDeputyId: Swift.String,
                    limit: Swift.Int? = nil
                ) {
                    self.otherDeputyId = otherDeputyId
                    self.limit = limit
                }
            }
            public var query: Operations.GetDivergingVotes.Input.Query
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetDivergingVotes.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetDivergingVotes.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetDivergingVotes.Input.Headers
            public init(
                path: Operations.GetDivergingVotes.Input.Path,
                query: Operations.GetDivergingVotes.Input.Query,
                headers: Operations.GetDivergingVotes.Input.Headers = .init()
            ) {
                self.path = path
                self.query = query
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.DeputyDivergingVotesResponse)
                    public var json: Components.Schemas.DeputyDivergingVotesResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetDivergingVotes.Output.Ok.Body
                public init(body: Operations.GetDivergingVotes.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetDivergingVotes.Output.Ok)
            public var ok: Operations.GetDivergingVotes.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetDivergingVotes.Output.UnprocessableContent.Body
                public init(body: Operations.GetDivergingVotes.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetDivergingVotes.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetDivergingVotes.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetDepartment {
        public static let id: Swift.String = "getDepartment"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var code: Swift.String
                public init(code: Swift.String) {
                    self.code = code
                }
            }
            public var path: Operations.GetDepartment.Input.Path
            public struct Query: Sendable, Hashable {
                public var splitVotesLimit: Swift.Int?
                public init(splitVotesLimit: Swift.Int? = nil) {
                    self.splitVotesLimit = splitVotesLimit
                }
            }
            public var query: Operations.GetDepartment.Input.Query
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetDepartment.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetDepartment.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetDepartment.Input.Headers
            public init(
                path: Operations.GetDepartment.Input.Path,
                query: Operations.GetDepartment.Input.Query = .init(),
                headers: Operations.GetDepartment.Input.Headers = .init()
            ) {
                self.path = path
                self.query = query
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.DepartmentDetail)
                    public var json: Components.Schemas.DepartmentDetail {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetDepartment.Output.Ok.Body
                public init(body: Operations.GetDepartment.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetDepartment.Output.Ok)
            public var ok: Operations.GetDepartment.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetDepartment.Output.UnprocessableContent.Body
                public init(body: Operations.GetDepartment.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetDepartment.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetDepartment.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum LocateCirconscription {
        public static let id: Swift.String = "locateCirconscription"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.LocateCirconscription.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.LocateCirconscription.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.LocateCirconscription.Input.Headers
            @frozen public enum Body: Sendable, Hashable {
                case json(Components.Schemas.LocateRequest)
            }
            public var body: Operations.LocateCirconscription.Input.Body
            public init(
                headers: Operations.LocateCirconscription.Input.Headers = .init(),
                body: Operations.LocateCirconscription.Input.Body
            ) {
                self.headers = headers
                self.body = body
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.LocateResponse)
                    public var json: Components.Schemas.LocateResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.LocateCirconscription.Output.Ok.Body
                public init(body: Operations.LocateCirconscription.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.LocateCirconscription.Output.Ok)
            public var ok: Operations.LocateCirconscription.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.LocateCirconscription.Output.UnprocessableContent.Body
                public init(body: Operations.LocateCirconscription.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.LocateCirconscription.Output.UnprocessableContent)
            public var unprocessableContent: Operations.LocateCirconscription.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum ListAbroadCirconscriptions {
        public static let id: Swift.String = "listAbroadCirconscriptions"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListAbroadCirconscriptions.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListAbroadCirconscriptions.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ListAbroadCirconscriptions.Input.Headers
            public init(headers: Operations.ListAbroadCirconscriptions.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json([Components.Schemas.AbroadSeat])
                    public var json: [Components.Schemas.AbroadSeat] {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ListAbroadCirconscriptions.Output.Ok.Body
                public init(body: Operations.ListAbroadCirconscriptions.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ListAbroadCirconscriptions.Output.Ok)
            public var ok: Operations.ListAbroadCirconscriptions.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum ListGroups {
        public static let id: Swift.String = "listGroups"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListGroups.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListGroups.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ListGroups.Input.Headers
            public init(headers: Operations.ListGroups.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.GroupListResponse)
                    public var json: Components.Schemas.GroupListResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ListGroups.Output.Ok.Body
                public init(body: Operations.ListGroups.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ListGroups.Output.Ok)
            public var ok: Operations.ListGroups.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetGroup {
        public static let id: Swift.String = "getGroup"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var slug: Swift.String
                public init(slug: Swift.String) {
                    self.slug = slug
                }
            }
            public var path: Operations.GetGroup.Input.Path
            public struct Query: Sendable, Hashable {
                public var dissidentsLimit: Swift.Int?
                public var dividedVotesLimit: Swift.Int?
                public var recentScrutinsLimit: Swift.Int?
                public init(
                    dissidentsLimit: Swift.Int? = nil,
                    dividedVotesLimit: Swift.Int? = nil,
                    recentScrutinsLimit: Swift.Int? = nil
                ) {
                    self.dissidentsLimit = dissidentsLimit
                    self.dividedVotesLimit = dividedVotesLimit
                    self.recentScrutinsLimit = recentScrutinsLimit
                }
            }
            public var query: Operations.GetGroup.Input.Query
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetGroup.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetGroup.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetGroup.Input.Headers
            public init(
                path: Operations.GetGroup.Input.Path,
                query: Operations.GetGroup.Input.Query = .init(),
                headers: Operations.GetGroup.Input.Headers = .init()
            ) {
                self.path = path
                self.query = query
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.GroupDetail)
                    public var json: Components.Schemas.GroupDetail {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetGroup.Output.Ok.Body
                public init(body: Operations.GetGroup.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetGroup.Output.Ok)
            public var ok: Operations.GetGroup.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetGroup.Output.UnprocessableContent.Body
                public init(body: Operations.GetGroup.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetGroup.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetGroup.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetTheme {
        public static let id: Swift.String = "getTheme"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var slug: Swift.String
                public init(slug: Swift.String) {
                    self.slug = slug
                }
            }
            public var path: Operations.GetTheme.Input.Path
            public struct Query: Sendable, Hashable {
                public var limit: Swift.Int?
                public var offset: Swift.Int?
                public init(
                    limit: Swift.Int? = nil,
                    offset: Swift.Int? = nil
                ) {
                    self.limit = limit
                    self.offset = offset
                }
            }
            public var query: Operations.GetTheme.Input.Query
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetTheme.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetTheme.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetTheme.Input.Headers
            public init(
                path: Operations.GetTheme.Input.Path,
                query: Operations.GetTheme.Input.Query = .init(),
                headers: Operations.GetTheme.Input.Headers = .init()
            ) {
                self.path = path
                self.query = query
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.ThemeDetail)
                    public var json: Components.Schemas.ThemeDetail {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetTheme.Output.Ok.Body
                public init(body: Operations.GetTheme.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetTheme.Output.Ok)
            public var ok: Operations.GetTheme.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetTheme.Output.UnprocessableContent.Body
                public init(body: Operations.GetTheme.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetTheme.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetTheme.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetQuestions {
        public static let id: Swift.String = "getQuestions"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetQuestions.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetQuestions.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetQuestions.Input.Headers
            public init(headers: Operations.GetQuestions.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.QuizQuestionsResponse)
                    public var json: Components.Schemas.QuizQuestionsResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetQuestions.Output.Ok.Body
                public init(body: Operations.GetQuestions.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetQuestions.Output.Ok)
            public var ok: Operations.GetQuestions.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetWeekly {
        public static let id: Swift.String = "getWeekly"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetWeekly.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetWeekly.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetWeekly.Input.Headers
            public init(headers: Operations.GetWeekly.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.QuizWeeklyQuestion)
                    public var json: Components.Schemas.QuizWeeklyQuestion {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetWeekly.Output.Ok.Body
                public init(body: Operations.GetWeekly.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetWeekly.Output.Ok)
            public var ok: Operations.GetWeekly.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct NotFound: Sendable, Hashable {
                public init() {}
            }
            case notFound(Operations.GetWeekly.Output.NotFound)
            public static var notFound: Self {
                .notFound(.init())
            }
            public var notFound: Operations.GetWeekly.Output.NotFound {
                get throws {
                    switch self {
                    case let .notFound(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "notFound",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum Match {
        public static let id: Swift.String = "match"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.Match.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.Match.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.Match.Input.Headers
            @frozen public enum Body: Sendable, Hashable {
                case json(Components.Schemas.QuizMatchRequest)
            }
            public var body: Operations.Match.Input.Body
            public init(
                headers: Operations.Match.Input.Headers = .init(),
                body: Operations.Match.Input.Body
            ) {
                self.headers = headers
                self.body = body
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.QuizMatchResponse)
                    public var json: Components.Schemas.QuizMatchResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.Match.Output.Ok.Body
                public init(body: Operations.Match.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.Match.Output.Ok)
            public var ok: Operations.Match.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.Match.Output.UnprocessableContent.Body
                public init(body: Operations.Match.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.Match.Output.UnprocessableContent)
            public var unprocessableContent: Operations.Match.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum ShareResult {
        public static let id: Swift.String = "shareResult"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ShareResult.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ShareResult.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ShareResult.Input.Headers
            @frozen public enum Body: Sendable, Hashable {
                case json(Components.Schemas.QuizShareRequest)
            }
            public var body: Operations.ShareResult.Input.Body
            public init(
                headers: Operations.ShareResult.Input.Headers = .init(),
                body: Operations.ShareResult.Input.Body
            ) {
                self.headers = headers
                self.body = body
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.QuizShareResponse)
                    public var json: Components.Schemas.QuizShareResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ShareResult.Output.Ok.Body
                public init(body: Operations.ShareResult.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ShareResult.Output.Ok)
            public var ok: Operations.ShareResult.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ShareResult.Output.UnprocessableContent.Body
                public init(body: Operations.ShareResult.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.ShareResult.Output.UnprocessableContent)
            public var unprocessableContent: Operations.ShareResult.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetQuizShare {
        public static let id: Swift.String = "getQuizShare"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var shareId: Swift.String
                public init(shareId: Swift.String) {
                    self.shareId = shareId
                }
            }
            public var path: Operations.GetQuizShare.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetQuizShare.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetQuizShare.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetQuizShare.Input.Headers
            public init(
                path: Operations.GetQuizShare.Input.Path,
                headers: Operations.GetQuizShare.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.QuizShareResponse)
                    public var json: Components.Schemas.QuizShareResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetQuizShare.Output.Ok.Body
                public init(body: Operations.GetQuizShare.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetQuizShare.Output.Ok)
            public var ok: Operations.GetQuizShare.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetQuizShare.Output.UnprocessableContent.Body
                public init(body: Operations.GetQuizShare.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetQuizShare.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetQuizShare.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum ListVotes {
        public static let id: Swift.String = "listVotes"
        public struct Input: Sendable, Hashable {
            public struct Query: Sendable, Hashable {
                public var limit: Swift.Int?
                public var offset: Swift.Int?
                public var before: Swift.String?
                public var result: Swift.String?
                public var theme: Swift.String?
                public var search: Swift.String?
                public var kind: [Swift.String]?
                public init(
                    limit: Swift.Int? = nil,
                    offset: Swift.Int? = nil,
                    before: Swift.String? = nil,
                    result: Swift.String? = nil,
                    theme: Swift.String? = nil,
                    search: Swift.String? = nil,
                    kind: [Swift.String]? = nil
                ) {
                    self.limit = limit
                    self.offset = offset
                    self.before = before
                    self.result = result
                    self.theme = theme
                    self.search = search
                    self.kind = kind
                }
            }
            public var query: Operations.ListVotes.Input.Query
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListVotes.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListVotes.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ListVotes.Input.Headers
            public init(
                query: Operations.ListVotes.Input.Query = .init(),
                headers: Operations.ListVotes.Input.Headers = .init()
            ) {
                self.query = query
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.VoteListResponse)
                    public var json: Components.Schemas.VoteListResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ListVotes.Output.Ok.Body
                public init(body: Operations.ListVotes.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ListVotes.Output.Ok)
            public var ok: Operations.ListVotes.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ListVotes.Output.UnprocessableContent.Body
                public init(body: Operations.ListVotes.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.ListVotes.Output.UnprocessableContent)
            public var unprocessableContent: Operations.ListVotes.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum LatestVotes {
        public static let id: Swift.String = "latestVotes"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.LatestVotes.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.LatestVotes.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.LatestVotes.Input.Headers
            public init(headers: Operations.LatestVotes.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json([Components.Schemas.VoteSummary])
                    public var json: [Components.Schemas.VoteSummary] {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.LatestVotes.Output.Ok.Body
                public init(body: Operations.LatestVotes.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.LatestVotes.Output.Ok)
            public var ok: Operations.LatestVotes.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum ExportVotePositionsCsv {
        public static let id: Swift.String = "exportVotePositionsCsv"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var voteId: Swift.String
                public init(voteId: Swift.String) {
                    self.voteId = voteId
                }
            }
            public var path: Operations.ExportVotePositionsCsv.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ExportVotePositionsCsv.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ExportVotePositionsCsv.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ExportVotePositionsCsv.Input.Headers
            public init(
                path: Operations.ExportVotePositionsCsv.Input.Path,
                headers: Operations.ExportVotePositionsCsv.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(OpenAPIRuntime.OpenAPIValueContainer)
                    public var json: OpenAPIRuntime.OpenAPIValueContainer {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ExportVotePositionsCsv.Output.Ok.Body
                public init(body: Operations.ExportVotePositionsCsv.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ExportVotePositionsCsv.Output.Ok)
            public var ok: Operations.ExportVotePositionsCsv.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ExportVotePositionsCsv.Output.UnprocessableContent.Body
                public init(body: Operations.ExportVotePositionsCsv.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.ExportVotePositionsCsv.Output.UnprocessableContent)
            public var unprocessableContent: Operations.ExportVotePositionsCsv.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetVote {
        public static let id: Swift.String = "getVote"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var voteId: Swift.String
                public init(voteId: Swift.String) {
                    self.voteId = voteId
                }
            }
            public var path: Operations.GetVote.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetVote.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetVote.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetVote.Input.Headers
            public init(
                path: Operations.GetVote.Input.Path,
                headers: Operations.GetVote.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.VoteDetail)
                    public var json: Components.Schemas.VoteDetail {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetVote.Output.Ok.Body
                public init(body: Operations.GetVote.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetVote.Output.Ok)
            public var ok: Operations.GetVote.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetVote.Output.UnprocessableContent.Body
                public init(body: Operations.GetVote.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetVote.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetVote.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum ListLois {
        public static let id: Swift.String = "listLois"
        public struct Input: Sendable, Hashable {
            public struct Query: Sendable, Hashable {
                public var status: Swift.String?
                public var theme: Swift.String?
                public var limit: Swift.Int?
                public var offset: Swift.Int?
                public init(
                    status: Swift.String? = nil,
                    theme: Swift.String? = nil,
                    limit: Swift.Int? = nil,
                    offset: Swift.Int? = nil
                ) {
                    self.status = status
                    self.theme = theme
                    self.limit = limit
                    self.offset = offset
                }
            }
            public var query: Operations.ListLois.Input.Query
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListLois.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListLois.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ListLois.Input.Headers
            public init(
                query: Operations.ListLois.Input.Query = .init(),
                headers: Operations.ListLois.Input.Headers = .init()
            ) {
                self.query = query
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.LoiListResponse)
                    public var json: Components.Schemas.LoiListResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ListLois.Output.Ok.Body
                public init(body: Operations.ListLois.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ListLois.Output.Ok)
            public var ok: Operations.ListLois.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ListLois.Output.UnprocessableContent.Body
                public init(body: Operations.ListLois.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.ListLois.Output.UnprocessableContent)
            public var unprocessableContent: Operations.ListLois.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetLoi {
        public static let id: Swift.String = "getLoi"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var dossierUid: Swift.String
                public init(dossierUid: Swift.String) {
                    self.dossierUid = dossierUid
                }
            }
            public var path: Operations.GetLoi.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetLoi.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetLoi.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetLoi.Input.Headers
            public init(
                path: Operations.GetLoi.Input.Path,
                headers: Operations.GetLoi.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.LoiDetail)
                    public var json: Components.Schemas.LoiDetail {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetLoi.Output.Ok.Body
                public init(body: Operations.GetLoi.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetLoi.Output.Ok)
            public var ok: Operations.GetLoi.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetLoi.Output.UnprocessableContent.Body
                public init(body: Operations.GetLoi.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetLoi.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetLoi.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum ListLoiAmendements {
        public static let id: Swift.String = "listLoiAmendements"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var dossierUid: Swift.String
                public init(dossierUid: Swift.String) {
                    self.dossierUid = dossierUid
                }
            }
            public var path: Operations.ListLoiAmendements.Input.Path
            public struct Query: Sendable, Hashable {
                public var acteUid: Swift.String?
                public var limit: Swift.Int?
                public var offset: Swift.Int?
                public init(
                    acteUid: Swift.String? = nil,
                    limit: Swift.Int? = nil,
                    offset: Swift.Int? = nil
                ) {
                    self.acteUid = acteUid
                    self.limit = limit
                    self.offset = offset
                }
            }
            public var query: Operations.ListLoiAmendements.Input.Query
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListLoiAmendements.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListLoiAmendements.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ListLoiAmendements.Input.Headers
            public init(
                path: Operations.ListLoiAmendements.Input.Path,
                query: Operations.ListLoiAmendements.Input.Query = .init(),
                headers: Operations.ListLoiAmendements.Input.Headers = .init()
            ) {
                self.path = path
                self.query = query
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.LoiAmendementsResponse)
                    public var json: Components.Schemas.LoiAmendementsResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ListLoiAmendements.Output.Ok.Body
                public init(body: Operations.ListLoiAmendements.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ListLoiAmendements.Output.Ok)
            public var ok: Operations.ListLoiAmendements.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ListLoiAmendements.Output.UnprocessableContent.Body
                public init(body: Operations.ListLoiAmendements.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.ListLoiAmendements.Output.UnprocessableContent)
            public var unprocessableContent: Operations.ListLoiAmendements.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum Search {
        public static let id: Swift.String = "search"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.Search.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.Search.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.Search.Input.Headers
            @frozen public enum Body: Sendable, Hashable {
                case json(Components.Schemas.SearchRequest)
            }
            public var body: Operations.Search.Input.Body
            public init(
                headers: Operations.Search.Input.Headers = .init(),
                body: Operations.Search.Input.Body
            ) {
                self.headers = headers
                self.body = body
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.SearchResponse)
                    public var json: Components.Schemas.SearchResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.Search.Output.Ok.Body
                public init(body: Operations.Search.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.Search.Output.Ok)
            public var ok: Operations.Search.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.Search.Output.UnprocessableContent.Body
                public init(body: Operations.Search.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.Search.Output.UnprocessableContent)
            public var unprocessableContent: Operations.Search.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum ShareAnswer {
        public static let id: Swift.String = "shareAnswer"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ShareAnswer.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ShareAnswer.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ShareAnswer.Input.Headers
            @frozen public enum Body: Sendable, Hashable {
                case json(Components.Schemas.ShareRequest)
            }
            public var body: Operations.ShareAnswer.Input.Body
            public init(
                headers: Operations.ShareAnswer.Input.Headers = .init(),
                body: Operations.ShareAnswer.Input.Body
            ) {
                self.headers = headers
                self.body = body
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.ShareResponse)
                    public var json: Components.Schemas.ShareResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ShareAnswer.Output.Ok.Body
                public init(body: Operations.ShareAnswer.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ShareAnswer.Output.Ok)
            public var ok: Operations.ShareAnswer.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ShareAnswer.Output.UnprocessableContent.Body
                public init(body: Operations.ShareAnswer.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.ShareAnswer.Output.UnprocessableContent)
            public var unprocessableContent: Operations.ShareAnswer.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetChatShare {
        public static let id: Swift.String = "getChatShare"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var shareId: Swift.String
                public init(shareId: Swift.String) {
                    self.shareId = shareId
                }
            }
            public var path: Operations.GetChatShare.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetChatShare.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetChatShare.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetChatShare.Input.Headers
            public init(
                path: Operations.GetChatShare.Input.Path,
                headers: Operations.GetChatShare.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.ShareResponse)
                    public var json: Components.Schemas.ShareResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetChatShare.Output.Ok.Body
                public init(body: Operations.GetChatShare.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetChatShare.Output.Ok)
            public var ok: Operations.GetChatShare.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetChatShare.Output.UnprocessableContent.Body
                public init(body: Operations.GetChatShare.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetChatShare.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetChatShare.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum Verify {
        public static let id: Swift.String = "verify"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.Verify.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.Verify.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.Verify.Input.Headers
            @frozen public enum Body: Sendable, Hashable {
                case json(Components.Schemas.VerifyRequest)
            }
            public var body: Operations.Verify.Input.Body
            public init(
                headers: Operations.Verify.Input.Headers = .init(),
                body: Operations.Verify.Input.Body
            ) {
                self.headers = headers
                self.body = body
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.VerifyResponse)
                    public var json: Components.Schemas.VerifyResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.Verify.Output.Ok.Body
                public init(body: Operations.Verify.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.Verify.Output.Ok)
            public var ok: Operations.Verify.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.Verify.Output.UnprocessableContent.Body
                public init(body: Operations.Verify.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.Verify.Output.UnprocessableContent)
            public var unprocessableContent: Operations.Verify.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetVerification {
        public static let id: Swift.String = "getVerification"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var verificationId: Swift.String
                public init(verificationId: Swift.String) {
                    self.verificationId = verificationId
                }
            }
            public var path: Operations.GetVerification.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetVerification.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetVerification.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetVerification.Input.Headers
            public init(
                path: Operations.GetVerification.Input.Path,
                headers: Operations.GetVerification.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.VerifyResponse)
                    public var json: Components.Schemas.VerifyResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetVerification.Output.Ok.Body
                public init(body: Operations.GetVerification.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetVerification.Output.Ok)
            public var ok: Operations.GetVerification.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetVerification.Output.UnprocessableContent.Body
                public init(body: Operations.GetVerification.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetVerification.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetVerification.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetKeyUsage {
        public static let id: Swift.String = "getKeyUsage"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetKeyUsage.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetKeyUsage.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetKeyUsage.Input.Headers
            public init(headers: Operations.GetKeyUsage.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.ApiKeyUsageResponse)
                    public var json: Components.Schemas.ApiKeyUsageResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetKeyUsage.Output.Ok.Body
                public init(body: Operations.GetKeyUsage.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetKeyUsage.Output.Ok)
            public var ok: Operations.GetKeyUsage.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum SubmitChatFeedback {
        public static let id: Swift.String = "submitChatFeedback"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.SubmitChatFeedback.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.SubmitChatFeedback.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.SubmitChatFeedback.Input.Headers
            @frozen public enum Body: Sendable, Hashable {
                case json(Components.Schemas.ChatFeedbackRequest)
            }
            public var body: Operations.SubmitChatFeedback.Input.Body
            public init(
                headers: Operations.SubmitChatFeedback.Input.Headers = .init(),
                body: Operations.SubmitChatFeedback.Input.Body
            ) {
                self.headers = headers
                self.body = body
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.FeedbackResponse)
                    public var json: Components.Schemas.FeedbackResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.SubmitChatFeedback.Output.Ok.Body
                public init(body: Operations.SubmitChatFeedback.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.SubmitChatFeedback.Output.Ok)
            public var ok: Operations.SubmitChatFeedback.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.SubmitChatFeedback.Output.UnprocessableContent.Body
                public init(body: Operations.SubmitChatFeedback.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.SubmitChatFeedback.Output.UnprocessableContent)
            public var unprocessableContent: Operations.SubmitChatFeedback.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum SubmitErrorReport {
        public static let id: Swift.String = "submitErrorReport"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.SubmitErrorReport.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.SubmitErrorReport.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.SubmitErrorReport.Input.Headers
            @frozen public enum Body: Sendable, Hashable {
                case json(Components.Schemas.ErrorReportRequest)
            }
            public var body: Operations.SubmitErrorReport.Input.Body
            public init(
                headers: Operations.SubmitErrorReport.Input.Headers = .init(),
                body: Operations.SubmitErrorReport.Input.Body
            ) {
                self.headers = headers
                self.body = body
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.FeedbackResponse)
                    public var json: Components.Schemas.FeedbackResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.SubmitErrorReport.Output.Ok.Body
                public init(body: Operations.SubmitErrorReport.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.SubmitErrorReport.Output.Ok)
            public var ok: Operations.SubmitErrorReport.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.SubmitErrorReport.Output.UnprocessableContent.Body
                public init(body: Operations.SubmitErrorReport.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.SubmitErrorReport.Output.UnprocessableContent)
            public var unprocessableContent: Operations.SubmitErrorReport.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum RecordInstallEvent {
        public static let id: Swift.String = "recordInstallEvent"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.RecordInstallEvent.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.RecordInstallEvent.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.RecordInstallEvent.Input.Headers
            @frozen public enum Body: Sendable, Hashable {
                case json(Components.Schemas.InstallEventRequest)
            }
            public var body: Operations.RecordInstallEvent.Input.Body
            public init(
                headers: Operations.RecordInstallEvent.Input.Headers = .init(),
                body: Operations.RecordInstallEvent.Input.Body
            ) {
                self.headers = headers
                self.body = body
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.InstallEventResponse)
                    public var json: Components.Schemas.InstallEventResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.RecordInstallEvent.Output.Ok.Body
                public init(body: Operations.RecordInstallEvent.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.RecordInstallEvent.Output.Ok)
            public var ok: Operations.RecordInstallEvent.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.RecordInstallEvent.Output.UnprocessableContent.Body
                public init(body: Operations.RecordInstallEvent.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.RecordInstallEvent.Output.UnprocessableContent)
            public var unprocessableContent: Operations.RecordInstallEvent.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetAgenda {
        public static let id: Swift.String = "getAgenda"
        public struct Input: Sendable, Hashable {
            public struct Query: Sendable, Hashable {
                public var from: Swift.String?
                public var to: Swift.String?
                public init(
                    from: Swift.String? = nil,
                    to: Swift.String? = nil
                ) {
                    self.from = from
                    self.to = to
                }
            }
            public var query: Operations.GetAgenda.Input.Query
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetAgenda.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetAgenda.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetAgenda.Input.Headers
            public init(
                query: Operations.GetAgenda.Input.Query = .init(),
                headers: Operations.GetAgenda.Input.Headers = .init()
            ) {
                self.query = query
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.AgendaResponse)
                    public var json: Components.Schemas.AgendaResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetAgenda.Output.Ok.Body
                public init(body: Operations.GetAgenda.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetAgenda.Output.Ok)
            public var ok: Operations.GetAgenda.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetAgenda.Output.UnprocessableContent.Body
                public init(body: Operations.GetAgenda.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetAgenda.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetAgenda.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetFeed {
        public static let id: Swift.String = "getFeed"
        public struct Input: Sendable, Hashable {
            public struct Query: Sendable, Hashable {
                @frozen public enum TabPayload: String, Codable, Hashable, Sendable, CaseIterable {
                    case pourVous = "pour_vous"
                    case assemblee = "assemblee"
                }
                public var tab: Operations.GetFeed.Input.Query.TabPayload?
                public var deputyId: Swift.String?
                public var deputies: [Swift.String]?
                public var theme: [Swift.String]?
                public var week: Swift.String?
                public init(
                    tab: Operations.GetFeed.Input.Query.TabPayload? = nil,
                    deputyId: Swift.String? = nil,
                    deputies: [Swift.String]? = nil,
                    theme: [Swift.String]? = nil,
                    week: Swift.String? = nil
                ) {
                    self.tab = tab
                    self.deputyId = deputyId
                    self.deputies = deputies
                    self.theme = theme
                    self.week = week
                }
            }
            public var query: Operations.GetFeed.Input.Query
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetFeed.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetFeed.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetFeed.Input.Headers
            public init(
                query: Operations.GetFeed.Input.Query = .init(),
                headers: Operations.GetFeed.Input.Headers = .init()
            ) {
                self.query = query
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.FeedResponse)
                    public var json: Components.Schemas.FeedResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetFeed.Output.Ok.Body
                public init(body: Operations.GetFeed.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetFeed.Output.Ok)
            public var ok: Operations.GetFeed.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetFeed.Output.UnprocessableContent.Body
                public init(body: Operations.GetFeed.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetFeed.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetFeed.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetFeedWeek {
        public static let id: Swift.String = "getFeedWeek"
        public struct Input: Sendable, Hashable {
            public struct Query: Sendable, Hashable {
                public var deputyId: Swift.String?
                public var deputies: [Swift.String]?
                public var week: Swift.String?
                public init(
                    deputyId: Swift.String? = nil,
                    deputies: [Swift.String]? = nil,
                    week: Swift.String? = nil
                ) {
                    self.deputyId = deputyId
                    self.deputies = deputies
                    self.week = week
                }
            }
            public var query: Operations.GetFeedWeek.Input.Query
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetFeedWeek.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetFeedWeek.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetFeedWeek.Input.Headers
            public init(
                query: Operations.GetFeedWeek.Input.Query = .init(),
                headers: Operations.GetFeedWeek.Input.Headers = .init()
            ) {
                self.query = query
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.FeedWeekResponse)
                    public var json: Components.Schemas.FeedWeekResponse {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetFeedWeek.Output.Ok.Body
                public init(body: Operations.GetFeedWeek.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetFeedWeek.Output.Ok)
            public var ok: Operations.GetFeedWeek.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetFeedWeek.Output.UnprocessableContent.Body
                public init(body: Operations.GetFeedWeek.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.GetFeedWeek.Output.UnprocessableContent)
            public var unprocessableContent: Operations.GetFeedWeek.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetElection2027 {
        public static let id: Swift.String = "getElection2027"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetElection2027.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetElection2027.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetElection2027.Input.Headers
            public init(headers: Operations.GetElection2027.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.Election2027Response)
                    public var json: Components.Schemas.Election2027Response {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetElection2027.Output.Ok.Body
                public init(body: Operations.GetElection2027.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetElection2027.Output.Ok)
            public var ok: Operations.GetElection2027.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetMyProfile {
        public static let id: Swift.String = "getMyProfile"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetMyProfile.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetMyProfile.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetMyProfile.Input.Headers
            public init(headers: Operations.GetMyProfile.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.AccountProfile)
                    public var json: Components.Schemas.AccountProfile {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetMyProfile.Output.Ok.Body
                public init(body: Operations.GetMyProfile.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetMyProfile.Output.Ok)
            public var ok: Operations.GetMyProfile.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum CreateMyProfile {
        public static let id: Swift.String = "createMyProfile"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.CreateMyProfile.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.CreateMyProfile.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.CreateMyProfile.Input.Headers
            @frozen public enum Body: Sendable, Hashable {
                case json(Components.Schemas.ProfileFields)
            }
            public var body: Operations.CreateMyProfile.Input.Body?
            public init(
                headers: Operations.CreateMyProfile.Input.Headers = .init(),
                body: Operations.CreateMyProfile.Input.Body? = nil
            ) {
                self.headers = headers
                self.body = body
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Created: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.AccountProfile)
                    public var json: Components.Schemas.AccountProfile {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.CreateMyProfile.Output.Created.Body
                public init(body: Operations.CreateMyProfile.Output.Created.Body) {
                    self.body = body
                }
            }
            case created(Operations.CreateMyProfile.Output.Created)
            public var created: Operations.CreateMyProfile.Output.Created {
                get throws {
                    switch self {
                    case let .created(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "created",
                            response: self
                        )
                    }
                }
            }
            public struct Ok: Sendable, Hashable {
                public init() {}
            }
            case ok(Operations.CreateMyProfile.Output.Ok)
            public static var ok: Self {
                .ok(.init())
            }
            public var ok: Operations.CreateMyProfile.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.CreateMyProfile.Output.UnprocessableContent.Body
                public init(body: Operations.CreateMyProfile.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.CreateMyProfile.Output.UnprocessableContent)
            public var unprocessableContent: Operations.CreateMyProfile.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum UpdateMyProfile {
        public static let id: Swift.String = "updateMyProfile"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.UpdateMyProfile.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.UpdateMyProfile.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.UpdateMyProfile.Input.Headers
            @frozen public enum Body: Sendable, Hashable {
                case json(Components.Schemas.ProfileFields)
            }
            public var body: Operations.UpdateMyProfile.Input.Body
            public init(
                headers: Operations.UpdateMyProfile.Input.Headers = .init(),
                body: Operations.UpdateMyProfile.Input.Body
            ) {
                self.headers = headers
                self.body = body
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.AccountProfile)
                    public var json: Components.Schemas.AccountProfile {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.UpdateMyProfile.Output.Ok.Body
                public init(body: Operations.UpdateMyProfile.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.UpdateMyProfile.Output.Ok)
            public var ok: Operations.UpdateMyProfile.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.UpdateMyProfile.Output.UnprocessableContent.Body
                public init(body: Operations.UpdateMyProfile.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.UpdateMyProfile.Output.UnprocessableContent)
            public var unprocessableContent: Operations.UpdateMyProfile.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum DeleteMyAccount {
        public static let id: Swift.String = "deleteMyAccount"
        public struct Input: Sendable, Hashable {
            public init() {}
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct NoContent: Sendable, Hashable {
                public init() {}
            }
            case noContent(Operations.DeleteMyAccount.Output.NoContent)
            public static var noContent: Self {
                .noContent(.init())
            }
            public var noContent: Operations.DeleteMyAccount.Output.NoContent {
                get throws {
                    switch self {
                    case let .noContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "noContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
    }
    public enum ExportMyData {
        public static let id: Swift.String = "exportMyData"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ExportMyData.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ExportMyData.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ExportMyData.Input.Headers
            public init(headers: Operations.ExportMyData.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.AccountExport)
                    public var json: Components.Schemas.AccountExport {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ExportMyData.Output.Ok.Body
                public init(body: Operations.ExportMyData.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ExportMyData.Output.Ok)
            public var ok: Operations.ExportMyData.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum ListFollowedDeputies {
        public static let id: Swift.String = "listFollowedDeputies"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListFollowedDeputies.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListFollowedDeputies.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ListFollowedDeputies.Input.Headers
            public init(headers: Operations.ListFollowedDeputies.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json([Components.Schemas.AccountFollowedDeputy])
                    public var json: [Components.Schemas.AccountFollowedDeputy] {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ListFollowedDeputies.Output.Ok.Body
                public init(body: Operations.ListFollowedDeputies.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ListFollowedDeputies.Output.Ok)
            public var ok: Operations.ListFollowedDeputies.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum FollowDeputy {
        public static let id: Swift.String = "followDeputy"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var deputyId: Swift.String
                public init(deputyId: Swift.String) {
                    self.deputyId = deputyId
                }
            }
            public var path: Operations.FollowDeputy.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.FollowDeputy.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.FollowDeputy.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.FollowDeputy.Input.Headers
            public init(
                path: Operations.FollowDeputy.Input.Path,
                headers: Operations.FollowDeputy.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct NoContent: Sendable, Hashable {
                public init() {}
            }
            case noContent(Operations.FollowDeputy.Output.NoContent)
            public static var noContent: Self {
                .noContent(.init())
            }
            public var noContent: Operations.FollowDeputy.Output.NoContent {
                get throws {
                    switch self {
                    case let .noContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "noContent",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.FollowDeputy.Output.UnprocessableContent.Body
                public init(body: Operations.FollowDeputy.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.FollowDeputy.Output.UnprocessableContent)
            public var unprocessableContent: Operations.FollowDeputy.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum UnfollowDeputy {
        public static let id: Swift.String = "unfollowDeputy"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var deputyId: Swift.String
                public init(deputyId: Swift.String) {
                    self.deputyId = deputyId
                }
            }
            public var path: Operations.UnfollowDeputy.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.UnfollowDeputy.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.UnfollowDeputy.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.UnfollowDeputy.Input.Headers
            public init(
                path: Operations.UnfollowDeputy.Input.Path,
                headers: Operations.UnfollowDeputy.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct NoContent: Sendable, Hashable {
                public init() {}
            }
            case noContent(Operations.UnfollowDeputy.Output.NoContent)
            public static var noContent: Self {
                .noContent(.init())
            }
            public var noContent: Operations.UnfollowDeputy.Output.NoContent {
                get throws {
                    switch self {
                    case let .noContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "noContent",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.UnfollowDeputy.Output.UnprocessableContent.Body
                public init(body: Operations.UnfollowDeputy.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.UnfollowDeputy.Output.UnprocessableContent)
            public var unprocessableContent: Operations.UnfollowDeputy.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum ListFollowedThemes {
        public static let id: Swift.String = "listFollowedThemes"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListFollowedThemes.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListFollowedThemes.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ListFollowedThemes.Input.Headers
            public init(headers: Operations.ListFollowedThemes.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json([Components.Schemas.AccountFollowedTheme])
                    public var json: [Components.Schemas.AccountFollowedTheme] {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ListFollowedThemes.Output.Ok.Body
                public init(body: Operations.ListFollowedThemes.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ListFollowedThemes.Output.Ok)
            public var ok: Operations.ListFollowedThemes.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum FollowTheme {
        public static let id: Swift.String = "followTheme"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var slug: Swift.String
                public init(slug: Swift.String) {
                    self.slug = slug
                }
            }
            public var path: Operations.FollowTheme.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.FollowTheme.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.FollowTheme.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.FollowTheme.Input.Headers
            public init(
                path: Operations.FollowTheme.Input.Path,
                headers: Operations.FollowTheme.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct NoContent: Sendable, Hashable {
                public init() {}
            }
            case noContent(Operations.FollowTheme.Output.NoContent)
            public static var noContent: Self {
                .noContent(.init())
            }
            public var noContent: Operations.FollowTheme.Output.NoContent {
                get throws {
                    switch self {
                    case let .noContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "noContent",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.FollowTheme.Output.UnprocessableContent.Body
                public init(body: Operations.FollowTheme.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.FollowTheme.Output.UnprocessableContent)
            public var unprocessableContent: Operations.FollowTheme.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum UnfollowTheme {
        public static let id: Swift.String = "unfollowTheme"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var slug: Swift.String
                public init(slug: Swift.String) {
                    self.slug = slug
                }
            }
            public var path: Operations.UnfollowTheme.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.UnfollowTheme.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.UnfollowTheme.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.UnfollowTheme.Input.Headers
            public init(
                path: Operations.UnfollowTheme.Input.Path,
                headers: Operations.UnfollowTheme.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct NoContent: Sendable, Hashable {
                public init() {}
            }
            case noContent(Operations.UnfollowTheme.Output.NoContent)
            public static var noContent: Self {
                .noContent(.init())
            }
            public var noContent: Operations.UnfollowTheme.Output.NoContent {
                get throws {
                    switch self {
                    case let .noContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "noContent",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.UnfollowTheme.Output.UnprocessableContent.Body
                public init(body: Operations.UnfollowTheme.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.UnfollowTheme.Output.UnprocessableContent)
            public var unprocessableContent: Operations.UnfollowTheme.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum ListBookmarks {
        public static let id: Swift.String = "listBookmarks"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListBookmarks.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.ListBookmarks.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.ListBookmarks.Input.Headers
            public init(headers: Operations.ListBookmarks.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json([Components.Schemas.AccountBookmark])
                    public var json: [Components.Schemas.AccountBookmark] {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.ListBookmarks.Output.Ok.Body
                public init(body: Operations.ListBookmarks.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.ListBookmarks.Output.Ok)
            public var ok: Operations.ListBookmarks.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum AddBookmark {
        public static let id: Swift.String = "addBookmark"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var voteId: Swift.String
                public init(voteId: Swift.String) {
                    self.voteId = voteId
                }
            }
            public var path: Operations.AddBookmark.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.AddBookmark.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.AddBookmark.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.AddBookmark.Input.Headers
            public init(
                path: Operations.AddBookmark.Input.Path,
                headers: Operations.AddBookmark.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct NoContent: Sendable, Hashable {
                public init() {}
            }
            case noContent(Operations.AddBookmark.Output.NoContent)
            public static var noContent: Self {
                .noContent(.init())
            }
            public var noContent: Operations.AddBookmark.Output.NoContent {
                get throws {
                    switch self {
                    case let .noContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "noContent",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.AddBookmark.Output.UnprocessableContent.Body
                public init(body: Operations.AddBookmark.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.AddBookmark.Output.UnprocessableContent)
            public var unprocessableContent: Operations.AddBookmark.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum RemoveBookmark {
        public static let id: Swift.String = "removeBookmark"
        public struct Input: Sendable, Hashable {
            public struct Path: Sendable, Hashable {
                public var voteId: Swift.String
                public init(voteId: Swift.String) {
                    self.voteId = voteId
                }
            }
            public var path: Operations.RemoveBookmark.Input.Path
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.RemoveBookmark.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.RemoveBookmark.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.RemoveBookmark.Input.Headers
            public init(
                path: Operations.RemoveBookmark.Input.Path,
                headers: Operations.RemoveBookmark.Input.Headers = .init()
            ) {
                self.path = path
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct NoContent: Sendable, Hashable {
                public init() {}
            }
            case noContent(Operations.RemoveBookmark.Output.NoContent)
            public static var noContent: Self {
                .noContent(.init())
            }
            public var noContent: Operations.RemoveBookmark.Output.NoContent {
                get throws {
                    switch self {
                    case let .noContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "noContent",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.RemoveBookmark.Output.UnprocessableContent.Body
                public init(body: Operations.RemoveBookmark.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.RemoveBookmark.Output.UnprocessableContent)
            public var unprocessableContent: Operations.RemoveBookmark.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum GetPreferences {
        public static let id: Swift.String = "getPreferences"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetPreferences.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetPreferences.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetPreferences.Input.Headers
            public init(headers: Operations.GetPreferences.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.AccountNotificationPreferences)
                    public var json: Components.Schemas.AccountNotificationPreferences {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetPreferences.Output.Ok.Body
                public init(body: Operations.GetPreferences.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetPreferences.Output.Ok)
            public var ok: Operations.GetPreferences.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum UpdatePreferences {
        public static let id: Swift.String = "updatePreferences"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.UpdatePreferences.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.UpdatePreferences.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.UpdatePreferences.Input.Headers
            @frozen public enum Body: Sendable, Hashable {
                case json(Components.Schemas.NotificationPreferencesUpdate)
            }
            public var body: Operations.UpdatePreferences.Input.Body
            public init(
                headers: Operations.UpdatePreferences.Input.Headers = .init(),
                body: Operations.UpdatePreferences.Input.Body
            ) {
                self.headers = headers
                self.body = body
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.AccountNotificationPreferences)
                    public var json: Components.Schemas.AccountNotificationPreferences {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.UpdatePreferences.Output.Ok.Body
                public init(body: Operations.UpdatePreferences.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.UpdatePreferences.Output.Ok)
            public var ok: Operations.UpdatePreferences.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            public struct UnprocessableContent: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.HTTPValidationError)
                    public var json: Components.Schemas.HTTPValidationError {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.UpdatePreferences.Output.UnprocessableContent.Body
                public init(body: Operations.UpdatePreferences.Output.UnprocessableContent.Body) {
                    self.body = body
                }
            }
            case unprocessableContent(Operations.UpdatePreferences.Output.UnprocessableContent)
            public var unprocessableContent: Operations.UpdatePreferences.Output.UnprocessableContent {
                get throws {
                    switch self {
                    case let .unprocessableContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "unprocessableContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum DeletePreferences {
        public static let id: Swift.String = "deletePreferences"
        public struct Input: Sendable, Hashable {
            public init() {}
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct NoContent: Sendable, Hashable {
                public init() {}
            }
            case noContent(Operations.DeletePreferences.Output.NoContent)
            public static var noContent: Self {
                .noContent(.init())
            }
            public var noContent: Operations.DeletePreferences.Output.NoContent {
                get throws {
                    switch self {
                    case let .noContent(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "noContent",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
    }
    public enum GetAppConfig {
        public static let id: Swift.String = "getAppConfig"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetAppConfig.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.GetAppConfig.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.GetAppConfig.Input.Headers
            public init(headers: Operations.GetAppConfig.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(Components.Schemas.AppConfig)
                    public var json: Components.Schemas.AppConfig {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.GetAppConfig.Output.Ok.Body
                public init(body: Operations.GetAppConfig.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.GetAppConfig.Output.Ok)
            public var ok: Operations.GetAppConfig.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum Health {
        public static let id: Swift.String = "health"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.Health.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.Health.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.Health.Input.Headers
            public init(headers: Operations.Health.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(OpenAPIRuntime.OpenAPIValueContainer)
                    public var json: OpenAPIRuntime.OpenAPIValueContainer {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.Health.Output.Ok.Body
                public init(body: Operations.Health.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.Health.Output.Ok)
            public var ok: Operations.Health.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
    public enum HealthFreshness {
        public static let id: Swift.String = "healthFreshness"
        public struct Input: Sendable, Hashable {
            public struct Headers: Sendable, Hashable {
                public var accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.HealthFreshness.AcceptableContentType>]
                public init(accept: [OpenAPIRuntime.AcceptHeaderContentType<Operations.HealthFreshness.AcceptableContentType>] = .defaultValues()) {
                    self.accept = accept
                }
            }
            public var headers: Operations.HealthFreshness.Input.Headers
            public init(headers: Operations.HealthFreshness.Input.Headers = .init()) {
                self.headers = headers
            }
        }
        @frozen public enum Output: Sendable, Hashable {
            public struct Ok: Sendable, Hashable {
                @frozen public enum Body: Sendable, Hashable {
                    case json(OpenAPIRuntime.OpenAPIValueContainer)
                    public var json: OpenAPIRuntime.OpenAPIValueContainer {
                        get throws {
                            switch self {
                            case let .json(body):
                                return body
                            }
                        }
                    }
                }
                public var body: Operations.HealthFreshness.Output.Ok.Body
                public init(body: Operations.HealthFreshness.Output.Ok.Body) {
                    self.body = body
                }
            }
            case ok(Operations.HealthFreshness.Output.Ok)
            public var ok: Operations.HealthFreshness.Output.Ok {
                get throws {
                    switch self {
                    case let .ok(response):
                        return response
                    default:
                        try throwUnexpectedResponseStatus(
                            expectedStatus: "ok",
                            response: self
                        )
                    }
                }
            }
            case undocumented(statusCode: Swift.Int, OpenAPIRuntime.UndocumentedPayload)
        }
        @frozen public enum AcceptableContentType: AcceptableProtocol {
            case json
            case other(Swift.String)
            public init?(rawValue: Swift.String) {
                switch rawValue.lowercased() {
                case "application/json":
                    self = .json
                default:
                    self = .other(rawValue)
                }
            }
            public var rawValue: Swift.String {
                switch self {
                case let .other(string):
                    return string
                case .json:
                    return "application/json"
                }
            }
            public static var allCases: [Self] {
                [
                    .json
                ]
            }
        }
    }
}
