import Foundation
import Observation

nonisolated enum Position: String, Decodable {
    case member = "Member", executive = "Executive", leader = "Leader"
    var canEdit: Bool { self != .member }
}

nonisolated enum Audience: String, CaseIterable, Identifiable, Decodable {
    case everyone = "Everyone", executives = "Executives only"
    var id: Self { self }
    var api: String { self == .executives ? "executives" : "all" }

    init(from decoder: any Decoder) throws {
        self = try decoder.singleValueContainer().decode(String.self) == "executives" ? .executives : .everyone
    }
}

nonisolated enum TaskState: String, Decodable {
    case todo = "Todo", completed = "Completed"
    var api: String { self == .completed ? "complete" : "incomplete" }

    init(from decoder: any Decoder) throws {
        self = try decoder.singleValueContainer().decode(String.self) == "complete" ? .completed : .todo
    }
}

nonisolated enum FileStatus: String, Decodable {
    case pending, ready, error
}

enum MeetingPhase: String {
    case waiting = "Waiting", downloading = "Fetching", processing = "Needs summary", ready = "Ready", problem = "Problem"

    var symbol: String {
        switch self {
        case .waiting: "clock"
        case .downloading: "arrow.triangle.2.circlepath"
        case .processing: "doc.text"
        case .ready: "checkmark.circle"
        case .problem: "exclamationmark.triangle"
        }
    }
}

nonisolated struct Person: Identifiable, Hashable, Decodable {
    let id: Int
    let userName: String?
    let firstName: String?
    let lastName: String?

    enum CodingKeys: String, CodingKey {
        case id = "user_id", userName = "user_name", firstName = "first_name", lastName = "last_name"
    }

    var fullName: String {
        guard let firstName, let lastName else { return "Deleted user" }
        return "\(firstName) \(lastName)".capitalized
    }
    var shortName: String { firstName?.capitalized ?? "Deleted user" }
}

// Roster entries are a person's fields plus their position, flattened into one object.
nonisolated struct RosterEntry: Decodable {
    let person: Person
    let position: Position

    private enum CodingKeys: CodingKey { case position }

    init(from decoder: any Decoder) throws {
        person = try Person(from: decoder)
        position = try decoder.container(keyedBy: CodingKeys.self).decode(Position.self, forKey: .position)
    }
}

nonisolated struct Membership: Identifiable, Decodable {
    let id: Int
    let name: String
    let position: Position

    enum CodingKeys: String, CodingKey { case id = "org_id", name = "org_name", position }
}

nonisolated struct OrganizationName: Identifiable, Decodable {
    let id: Int
    let name: String

    enum CodingKeys: String, CodingKey { case id = "org_id", name = "org_name" }
}

nonisolated struct OrganizationSearch: Decodable {
    let found: Bool
    let organizations: [OrganizationName]
}

// One shape for task lists, task reads and a meeting's linked tasks; each omits some fields.
nonisolated struct TaskItem: Identifiable, Decodable {
    let id: Int
    let name: String
    let audience: Audience?
    let state: TaskState
    let due: Date?
    let assignees: [Person]
    let overview: String
    let toDos: [String]
    let historyCount: Int

    enum CodingKeys: String, CodingKey {
        case id = "task_id", name = "task_name", audience = "task_visibility", state = "status", due = "due_date"
        case assignees, overview, toDos = "to_dos", historyCount = "history_count"
    }

    init(from decoder: any Decoder) throws {
        let values = try decoder.container(keyedBy: CodingKeys.self)
        id = try values.decode(Int.self, forKey: .id)
        name = try values.decode(String.self, forKey: .name)
        audience = try values.decodeIfPresent(Audience.self, forKey: .audience)
        state = try values.decode(TaskState.self, forKey: .state)
        due = try values.decodeIfPresent(Date.self, forKey: .due)
        assignees = try values.decode([Person].self, forKey: .assignees)
        overview = try values.decodeIfPresent(String.self, forKey: .overview) ?? ""
        toDos = try values.decodeIfPresent([String].self, forKey: .toDos) ?? []
        historyCount = try values.decodeIfPresent(Int.self, forKey: .historyCount) ?? 0
    }
}

nonisolated struct Snapshot: Identifiable, Decodable {
    let id: Int
    let recorded: Date
    let name: String
    let audience: Audience
    let state: TaskState
    let overview: String
    let due: Date?
    let toDos: [String]
    let meetingID: Int?
    let meetingTitle: String?
    let editor: Person?
    let assignees: [Person]

    enum CodingKeys: String, CodingKey {
        case id = "task_history_id", recorded = "recorded_ts", name = "task_name", audience = "task_visibility", state = "status"
        case overview, due = "due_date", toDos = "to_dos", meetingID = "meeting_id", meetingTitle = "meeting_title", editor, assignees
    }
}

// A task the summary left out because an executives-only meeting can't assign it to an ordinary Member.
nonisolated struct SkippedTask: Hashable, Decodable {
    let name: String
    let due: Date?
    let assignees: [Person]

    enum CodingKeys: String, CodingKey { case name = "task_name", due = "due_date", assignees }
}

nonisolated struct ZoomMeeting: Identifiable, Decodable {
    let title: String
    let start: Date
    let zoomNumber: Int
    let apiMeetingID: Int
    let occurrenceID: String?
    var id: String { "\(apiMeetingID)-\(occurrenceID ?? "")" }

    enum CodingKeys: String, CodingKey {
        case title, start = "start_time", zoomNumber = "zoom_number", apiMeetingID = "api_meeting_id", occurrenceID = "occurrence_id"
    }
}

nonisolated struct ZoomSession: Identifiable, Decodable {
    let id: String
    let start: Date
    let end: Date

    enum CodingKeys: String, CodingKey { case id = "uuid", start = "start_time", end = "end_time" }
}

nonisolated struct Meeting: Identifiable, Decodable {
    let id: Int
    let title: String
    let time: Date
    let audience: Audience
    let hasHappened: Bool
    let transcriptStatus: FileStatus
    let summaryStatus: FileStatus
    let registeredBy: Person
    // Only /meetings/read returns the fields below; null summary fields mean the file couldn't be read.
    let topics: [String]?
    let decisions: [String]?
    let peopleMentioned: [Person]?
    let tasks: [TaskItem]?
    let tasksCreated: Int?
    let tasksUpdated: Int?
    let notApplied: [SkippedTask]?

    enum CodingKeys: String, CodingKey {
        case id = "meeting_id", title = "meeting_title", time = "meeting_time", audience = "meeting_visibility", hasHappened = "has_happened"
        case transcriptStatus = "transcript_status", summaryStatus = "summary_status", registeredBy = "registered_by"
        case topics, decisions, peopleMentioned = "people_mentioned", tasks, tasksCreated = "tasks_created_count"
        case tasksUpdated = "tasks_updated_count", notApplied = "not_applied"
    }

    var phase: MeetingPhase {
        if transcriptStatus == .error || summaryStatus == .error { return .problem }
        if summaryStatus == .ready { return .ready }
        if !hasHappened { return .waiting }
        return transcriptStatus == .pending ? .downloading : .processing
    }
}

nonisolated struct VisibilityChange: Decodable {
    let taskID: Int
    let taskName: String
    let removedAssignees: [Person]

    enum CodingKeys: String, CodingKey { case taskID = "task_id", taskName = "task_name", removedAssignees = "removed_assignees" }
}

nonisolated struct RemovedAssignment: Decodable {
    let taskID: Int
    let taskName: String

    enum CodingKeys: String, CodingKey { case taskID = "task_id", taskName = "task_name" }
}

private nonisolated struct OrganizationList: Decodable { let organizations: [Membership] }
private nonisolated struct OrganizationDetail: Decodable { let people: [RosterEntry] }
private nonisolated struct MeetingList: Decodable { let meetings: [Meeting] }
private nonisolated struct TaskHistory: Decodable { let history: [Snapshot] }
private nonisolated struct MeetingPreview: Decodable {
    let modifiedTasks: [VisibilityChange]
    enum CodingKeys: String, CodingKey { case modifiedTasks = "modified_tasks" }
}
private nonisolated struct RolePreview: Decodable {
    let removedAssignment: [RemovedAssignment]
    enum CodingKeys: String, CodingKey { case removedAssignment = "removed_assignment" }
}
private nonisolated struct TaskGroups: Decodable {
    let completed: [TaskItem]
    let incomplete: [TaskItem]
    enum CodingKeys: String, CodingKey { case completed = "completed_tasks", incomplete = "incompleted_tasks" }
}
private nonisolated struct ErrorReply: Decodable { let detail: String }
private nonisolated struct Login: Decodable {
    let userID: Int
    let ticket: String
    enum CodingKeys: String, CodingKey { case userID = "user_id", ticket }
}
private nonisolated struct ZoomMeetingList: Decodable { let meetings: [ZoomMeeting] }
private nonisolated struct ZoomSessionList: Decodable { let sessions: [ZoomSession] }
private nonisolated struct RegisteredMeeting: Decodable {
    let meetingID: Int
    enum CodingKeys: String, CodingKey { case meetingID = "meeting_id" }
}

nonisolated extension Date {
    // Due dates are calendar days, so they belong to the user's calendar rather than to UTC.
    init?(apiDay text: String) {
        let parts = text.split(separator: "-").compactMap { Int($0) }
        guard parts.count == 3, let date = Calendar.current.date(from: DateComponents(year: parts[0], month: parts[1], day: parts[2])) else { return nil }
        self = date
    }

    var apiDay: String {
        let parts = Calendar.current.dateComponents([.year, .month, .day], from: self)
        return String(format: "%04d-%02d-%02d", parts.year ?? 0, parts.month ?? 0, parts.day ?? 0)
    }
}

extension Result {
    var failure: Failure? {
        if case let .failure(error) = self { return error }
        return nil
    }
}

struct ChatLine: Identifiable {
    let id = UUID()
    let isQuestion: Bool
    var text: String
    var failure: String?
}

struct APIError: Error {
    let detail: String
    var status: Int?
    init(_ detail: String, status: Int? = nil) {
        self.detail = detail
        self.status = status
    }

    // Zoom routes answer 403 only when the caller must authorize Zoom again.
    var needsZoomConnection: Bool { status == 403 }
}

@Observable
final class AppModel {
    static let defaultServer = "https://34.46.152.14"

    var server = defaultServer
    var userID: Int?
    // The login ticket lives only in memory; it expires after an hour without requests anyway.
    private var ticket: String?
    var isSignedIn = false
    var sessionNotice: String?
    var zoomConnected = false
    var memberships: [Membership] = []
    var currentOrgID: Int?
    var roster: [RosterEntry] = []
    var meetings: [Meeting] = []
    var todoTasks: [TaskItem] = []
    var completedTasks: [TaskItem] = []
    var tasksMine = false
    var seenAssignments: Set<Int> = []
    var chat: [ChatLine] = []
    var isAnswering = false
    var chatNotice: String?

    private static let decoder = {
        let decoder = JSONDecoder()
        // Due dates arrive as bare YYYY-MM-DD days; every other date is a timestamp with a time zone.
        decoder.dateDecodingStrategy = .custom { decoder in
            let text = try decoder.singleValueContainer().decode(String.self)
            if text.count == 10, let day = Date(apiDay: text) { return day }
            return try Date(text, strategy: .iso8601)
        }
        return decoder
    }()

    // MARK: Requests

    private func request(_ path: String, _ body: [String: Any], timeout: TimeInterval = 60) -> URLRequest? {
        guard let url = URL(string: server)?.appending(path: path) else { return nil }
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.timeoutInterval = timeout
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        if let ticket { request.setValue("Bearer \(ticket)", forHTTPHeaderField: "Authorization") }
        request.httpBody = try? JSONSerialization.data(withJSONObject: body)
        return request
    }

    private func send(_ request: URLRequest?) async -> Result<Data, APIError> {
        guard let request, let reply = try? await URLSession.shared.data(for: request),
              let status = (reply.1 as? HTTPURLResponse)?.statusCode else { return .failure(APIError("Couldn't reach the server.")) }
        return (200..<300).contains(status) ? .success(reply.0) : .failure(Self.failure(in: reply.0, status: status))
    }

    private func post(_ path: String, _ args: [String: Any], timeout: TimeInterval = 60) async -> Result<Data, APIError> {
        guard let userID, ticket != nil else { return .failure(APIError("Sign in again.")) }
        let result = await send(request(path, ["user_id": userID, "args": args], timeout: timeout))
        // A rejected ticket means the session ended (expired, or replaced by a login elsewhere), so return to sign-in.
        if result.failure?.status == 401 { endSession(notice: "Your session ended. Sign in again.") }
        return result
    }

    private static func failure(in body: Data, status: Int?) -> APIError {
        APIError((try? decoder.decode(ErrorReply.self, from: body).detail) ?? "Something went wrong. Try again.", status: status)
    }

    private func read<Output: Decodable>(_ path: String, _ args: [String: Any] = [:]) async -> Result<Output, APIError> {
        await post(path, args).flatMap { body in
            Result { try Self.decoder.decode(Output.self, from: body) }.mapError { _ in APIError("The server's reply couldn't be read.") }
        }
    }

    private func change(_ path: String, _ args: [String: Any], timeout: TimeInterval = 60) async -> APIError? {
        await post(path, args, timeout: timeout).failure
    }

    private func inOrg(_ args: [String: Any]) -> [String: Any] {
        args.merging(["org_id": currentOrgID ?? 0]) { $1 }
    }

    // MARK: Session

    // Account creation and login are the only calls without a ticket, so they send args alone.
    func createAccount(server: String, userName: String, firstName: String, lastName: String, password: String) async -> APIError? {
        self.server = server.trimmingCharacters(in: .whitespacesAndNewlines)
        let args = ["user_name": userName, "first_name": firstName, "last_name": lastName, "password": password]
        if let error = await send(request("users/create", ["args": args])).failure { return error }
        return await signIn(server: server, userName: userName, password: password)
    }

    func signIn(server: String, userName: String, password: String) async -> APIError? {
        self.server = server.trimmingCharacters(in: .whitespacesAndNewlines)
        ticket = nil
        let result = await send(request("users/login", ["args": ["user_name": userName, "password": password]])).flatMap { body in
            Result { try Self.decoder.decode(Login.self, from: body) }.mapError { _ in APIError("The server's reply couldn't be read.") }
        }
        guard case let .success(login) = result else { return result.failure }
        userID = login.userID
        ticket = login.ticket
        zoomConnected = UserDefaults.standard.bool(forKey: zoomConnectionKey)
        if let error = await loadMemberships() {
            endSession(notice: nil)
            return error
        }
        currentOrgID = memberships.first?.id
        seenAssignments = []
        sessionNotice = nil
        isSignedIn = true
        return nil
    }

    func signOut() async {
        _ = await post("users/logout", [:])
        endSession(notice: nil)
    }

    private func endSession(notice: String?) {
        sessionNotice = notice
        ticket = nil
        zoomConnected = false
        isSignedIn = false
        userID = nil
        currentOrgID = nil
        memberships = []
        roster = []
        meetings = []
        todoTasks = []
        completedTasks = []
        chat = []
        chatNotice = nil
    }

    var currentOrg: Membership? { memberships.first { $0.id == currentOrgID } }
    var myPosition: Position { currentOrg?.position ?? .member }
    var me: Person? { roster.first { $0.person.id == userID }?.person }

    func position(of userID: Int) -> Position? {
        roster.first { $0.person.id == userID }?.position
    }

    func names(_ people: [Person]) -> String {
        people.map(\.fullName).sorted().joined(separator: ", ")
    }

    func shortNames(_ people: [Person]) -> String {
        let all = people.map(\.shortName).sorted()
        return all.count > 2 ? all.prefix(2).joined(separator: ", ") + " +\(all.count - 2)" : all.joined(separator: ", ")
    }

    // MARK: Loading

    @discardableResult
    func loadMemberships() async -> APIError? {
        let result: Result<OrganizationList, APIError> = await read("organizations/list")
        return result.map { memberships = $0.organizations }.failure
    }

    func loadOrganization() async -> APIError? {
        async let roster = loadRoster()
        async let meetings = loadMeetings()
        async let tasks = loadTasks()
        return await [roster, meetings, tasks].compactMap(\.self).first
    }

    @discardableResult
    func loadRoster() async -> APIError? {
        let result: Result<OrganizationDetail, APIError> = await read("organizations/read", inOrg([:]))
        return result.map { roster = $0.people }.failure
    }

    @discardableResult
    func loadMeetings() async -> APIError? {
        let result: Result<MeetingList, APIError> = await read("meetings/list", inOrg([:]))
        return result.map { meetings = $0.meetings }.failure
    }

    @discardableResult
    func loadTasks() async -> APIError? {
        let result: Result<TaskGroups, APIError> = await read("tasks/list", inOrg(["scope": tasksMine ? "mine" : "all"]))
        return result.map {
            todoTasks = $0.incomplete
            completedTasks = $0.completed
        }.failure
    }

    // MARK: Tasks

    func isNewToMe(_ task: TaskItem) -> Bool {
        task.assignees.contains { $0.id == userID } && !seenAssignments.contains(task.id)
    }

    var unseenAssignmentCount: Int { todoTasks.filter(isNewToMe).count }

    func readTask(_ id: Int) async -> Result<TaskItem, APIError> {
        await read("tasks/read", inOrg(["task_id": id]))
    }

    func taskHistory(_ id: Int) async -> Result<[Snapshot], APIError> {
        let result: Result<TaskHistory, APIError> = await read("tasks/history", inOrg(["task_id": id]))
        return result.map(\.history)
    }

    func createTask(name: String, audience: Audience, overview: String, due: Date?, toDos: [String], assignees: [Int]) async -> APIError? {
        let args: [String: Any] = [
            "task_name": name, "task_visibility": audience.api, "overview": overview,
            "due_date": due?.apiDay ?? NSNull(), "to_dos": toDos, "assignee_ids": assignees,
        ]
        if let error = await change("tasks/create", inOrg(args)) { return error }
        return await loadTasks()
    }

    // Every task edit names its endpoint and fields, then refreshes the lists that show the task.
    func changeTask(_ id: Int, _ endpoint: String, _ fields: [String: Any]) async -> APIError? {
        if let error = await change("tasks/\(endpoint)", inOrg(fields.merging(["task_id": id]) { $1 })) { return error }
        async let meetings = loadMeetings()
        async let tasks = loadTasks()
        return await [meetings, tasks].compactMap(\.self).first
    }

    func removedByRestricting(_ task: TaskItem) -> [Person] {
        task.assignees.filter { position(of: $0.id) == .member }
    }

    // MARK: Meetings

    var myProblemMeetingCount: Int {
        meetings.filter { $0.phase == .problem && $0.registeredBy.id == userID }.count
    }

    func readMeeting(_ id: Int) async -> Result<Meeting, APIError> {
        await read("meetings/read", inOrg(["meeting_id": id]))
    }

    func previewMeetingVisibility(_ id: Int, _ audience: Audience) async -> Result<[VisibilityChange], APIError> {
        let result: Result<MeetingPreview, APIError> = await read("meetings/visibility-preview", inOrg(["meeting_id": id, "meeting_visibility": audience.api]))
        return result.map(\.modifiedTasks)
    }

    func setMeetingVisibility(_ id: Int, _ audience: Audience, applyToLinkedTasks: Bool) async -> APIError? {
        let args: [String: Any] = ["meeting_id": id, "meeting_visibility": audience.api, "apply_to_linked_tasks": applyToLinkedTasks]
        if let error = await change("meetings/visibility", inOrg(args)) { return error }
        async let meetings = loadMeetings()
        async let tasks = loadTasks()
        return await [meetings, tasks].compactMap(\.self).first
    }

    func deleteMeeting(_ id: Int) async -> APIError? {
        if let error = await change("meetings/delete", inOrg(["meeting_id": id])) { return error }
        return await loadMeetings()
    }

    // MARK: Organization

    func rolePreview(_ memberID: Int, to position: Position) async -> Result<[RemovedAssignment], APIError> {
        let result: Result<RolePreview, APIError> = await read("organizations/member-role-preview", inOrg(["member_user_id": memberID, "position": position.rawValue]))
        return result.map(\.removedAssignment)
    }

    func changeRole(_ memberID: Int, to position: Position) async -> APIError? {
        if let error = await change("organizations/member-role", inOrg(["member_user_id": memberID, "position": position.rawValue])) { return error }
        async let roster = loadRoster()
        async let tasks = loadTasks()
        return await [roster, tasks].compactMap(\.self).first
    }

    func transferLeadership(to userID: Int) async -> APIError? {
        if let error = await change("organizations/transfer-leadership", inOrg(["new_leader_user_id": userID])) { return error }
        async let memberships = loadMemberships()
        async let roster = loadRoster()
        return await [memberships, roster].compactMap(\.self).first
    }

    func removeMember(_ userID: Int) async -> APIError? {
        if let error = await change("organizations/remove-member", inOrg(["member_user_id": userID])) { return error }
        async let roster = loadRoster()
        async let tasks = loadTasks()
        return await [roster, tasks].compactMap(\.self).first
    }

    func leaveCurrentOrg() async -> APIError? {
        if let error = await change("organizations/leave", inOrg([:])) { return error }
        return await reloadMemberships(selecting: nil)
    }

    func deleteCurrentOrg() async -> APIError? {
        if let error = await change("organizations/delete", inOrg([:])) { return error }
        return await reloadMemberships(selecting: nil)
    }

    private func reloadMemberships(selecting orgID: Int?) async -> APIError? {
        let error = await loadMemberships()
        currentOrgID = orgID ?? memberships.first?.id
        return error
    }

    func searchOrganizations(_ query: String) async -> Result<OrganizationSearch, APIError> {
        await read("organizations/search", ["query": query])
    }

    func join(_ orgID: Int) async -> APIError? {
        if let error = await change("organizations/add-member", ["org_id": orgID]) { return error }
        return await reloadMemberships(selecting: orgID)
    }

    func registerOrganization(_ name: String) async -> APIError? {
        let result: Result<OrganizationName, APIError> = await read("organizations/register", ["org_name": name])
        switch result {
        case let .success(org): return await reloadMemberships(selecting: org.id)
        case let .failure(error): return error
        }
    }

    // MARK: Zoom

    // The client ID is public by design; the secret and token exchange stay on the server.
    static let zoomClientID = "xGMURYwPRoe4u5jEkLeK4w"

    // Zoom only redirects to the callback registered for the app, which is this server's own route; it then forwards to ingenious://.
    func zoomAuthorizationURL(state: String) -> URL? {
        var components = URLComponents(string: "https://zoom.us/oauth/authorize")
        components?.queryItems = [
            URLQueryItem(name: "response_type", value: "code"),
            URLQueryItem(name: "client_id", value: Self.zoomClientID),
            URLQueryItem(name: "redirect_uri", value: server + "/oauth/zoom/callback"),
            URLQueryItem(name: "state", value: state),
        ]
        return components?.url
    }

    // The server has no connection-status API, so the app remembers what its own Zoom calls showed,
    // per server and account: success means connected, and only a 403 means Zoom must be connected again.
    private var zoomConnectionKey: String { "zoomConnected \(server) \(userID ?? 0)" }

    private func recordZoomAccess(_ error: APIError?) {
        guard error == nil || error?.needsZoomConnection == true else { return }
        zoomConnected = error == nil
        UserDefaults.standard.set(zoomConnected, forKey: zoomConnectionKey)
    }

    func connectZoom(code: String) async -> APIError? {
        let error = await change("zoom/connect", ["code": code])
        recordZoomAccess(error)
        return error
    }

    func findZoomMeetings(_ zoomNumber: Int) async -> Result<[ZoomMeeting], APIError> {
        let result: Result<ZoomMeetingList, APIError> = await read("zoom/meeting/check", ["zoom_number": zoomNumber])
        recordZoomAccess(result.failure)
        return result.map(\.meetings)
    }

    func registerMeeting(_ meeting: ZoomMeeting, title: String, audience: Audience) async -> APIError? {
        var args: [String: Any] = [
            "org_id": currentOrgID ?? 0, "meeting_visibility": audience.api, "title": title,
            "zoom_number": meeting.zoomNumber, "api_meeting_id": meeting.apiMeetingID,
        ]
        args["occurrence_id"] = meeting.occurrenceID
        let result: Result<RegisteredMeeting, APIError> = await read("zoom/meeting/add", args)
        recordZoomAccess(result.failure)
        if let error = result.failure { return error }
        return await loadMeetings()
    }

    func zoomSessions(_ meetingID: Int) async -> Result<[ZoomSession], APIError> {
        let result: Result<ZoomSessionList, APIError> = await read("zoom/meeting/sessions", ["meeting_id": meetingID])
        recordZoomAccess(result.failure)
        return result.map(\.sessions)
    }

    // A failed fetch after the session is linked still marks the meeting as happened, so the list reloads either way.
    func fetchZoomSummary(_ meetingID: Int, session: String) async -> APIError? {
        let error = await change("zoom/meeting/transcript", ["meeting_id": meetingID, "uuid": session])
        recordZoomAccess(error)
        let reloadError = await loadMeetings()
        return error ?? reloadError
    }

    // Extraction runs the model under the server's 120-second budget before it answers. A failure still
    // records an error status, so the lists reload either way.
    func createSummary(_ meetingID: Int) async -> APIError? {
        // Relative deadlines like "by Friday" resolve against the meeting's date where the user is.
        let error = await change("meetings/summary", ["meeting_id": meetingID, "timezone": TimeZone.current.identifier], timeout: 150)
        async let meetings = loadMeetings()
        async let tasks = loadTasks()
        return await [error, meetings, tasks].compactMap(\.self).first
    }

    // MARK: Account

    func deleteAccount() async -> APIError? {
        if let error = await change("users/delete", [:]) { return error }
        endSession(notice: nil)
        return nil
    }

    // MARK: Ask

    func ask(_ prompt: String) async {
        guard !isAnswering else {
            chatNotice = "You're still waiting on an answer. Try again when it finishes."
            return
        }
        chatNotice = nil
        isAnswering = true
        defer { isAnswering = false }
        chat.append(ChatLine(isQuestion: true, text: prompt))
        chat.append(ChatLine(isQuestion: false, text: ""))
        let index = chat.count - 1
        do {
            try await streamAnswer(prompt) { chat[index].text += $0 }
        } catch let error as APIError {
            chat[index].failure = error.detail
        } catch {
            chat[index].failure = "This answer couldn't be finished. Try again."
        }
    }

    // POST /chat replies with server-sent events: plain text chunks, then an optional error event, then done.
    private func streamAnswer(_ prompt: String, onText: (String) -> Void) async throws {
        // Tool rounds can leave the stream silent for most of the agent's 120-second budget, longer than the default 60-second idle limit.
        guard let userID, var request = request("chat", ["user_id": userID, "args": ["prompt": prompt]], timeout: 150) else { throw APIError("Sign in again.") }
        request.setValue("text/event-stream", forHTTPHeaderField: "Accept")
        let (bytes, response) = try await URLSession.shared.bytes(for: request)
        guard (response as? HTTPURLResponse)?.statusCode == 200 else {
            var body = Data()
            for try await byte in bytes { body.append(byte) }
            let status = (response as? HTTPURLResponse)?.statusCode
            if status == 401 { endSession(notice: "Your session ended. Sign in again.") }
            throw Self.failure(in: body, status: status)
        }
        // AsyncBytes.lines drops blank lines, and a blank line is what ends each event, so lines are split by hand.
        var line: [UInt8] = []
        var event = "message"
        var data: [String] = []
        for try await byte in bytes {
            guard byte == UInt8(ascii: "\n") else {
                line.append(byte)
                continue
            }
            let text = String(decoding: line.last == UInt8(ascii: "\r") ? line.dropLast() : line[...], as: UTF8.self)
            line = []
            if text.isEmpty {
                switch event {
                case "error": throw APIError(data.joined(separator: "\n"))
                case "done": return
                default: onText(data.joined(separator: "\n"))
                }
                event = "message"
                data = []
            } else if text.hasPrefix("event:") {
                event = text.dropFirst(6).trimmingCharacters(in: .whitespaces)
            } else if text.hasPrefix("data:") {
                let value = text.dropFirst(5)
                data.append(String(value.hasPrefix(" ") ? value.dropFirst() : value))
            }
        }
    }
}
