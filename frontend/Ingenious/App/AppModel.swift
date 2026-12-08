import Foundation
import Observation

/// REQUIRES: A JSON object with a string "detail" field.
/// MODIFIES: Nothing.
/// EFFECTS: The error message the server puts in the body of a non-2xx reply.
private nonisolated struct ErrorReply: Decodable { let detail: String }
/// REQUIRES: A JSON object with an integer "user_id" field and a string "ticket" field.
/// MODIFIES: Nothing.
/// EFFECTS: The user ID and session ticket that users/login returns.
private nonisolated struct Login: Decodable {
    let userID: Int
    let ticket: String
    enum CodingKeys: String, CodingKey { case userID = "user_id", ticket }
}

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: Shared observable app state: server address, signed-in user, in-memory ticket, organization data
///          (roster, meetings, tasks) and chat. Sends ticket-authenticated JSON POSTs to the server.
@Observable
final class AppModel {
    static let defaultServer = "https://34.134.20.230"

    var server = defaultServer
    var userID: Int?
    // The login ticket lives only in memory; it expires after an hour without requests anyway.
    private var ticket: String?
    var isSignedIn = false
    var sessionNotice: String?
    var zoomConnected = false
    var calendarSyncOn = false
    var calendarID: String?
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

    /// REQUIRES: body holds only JSON-serializable values.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns a JSON POST request to path under server, with body as its JSON body and the given
    ///          timeout. Adds the bearer ticket header if a ticket is held. Returns nil if server is no URL.
    func request(_ path: String, _ body: [String: Any], timeout: TimeInterval = 60) -> URLRequest? {
        guard let url = URL(string: server)?.appending(path: path) else { return nil }
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.timeoutInterval = timeout
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        if let ticket { request.setValue("Bearer \(ticket)", forHTTPHeaderField: "Authorization") }
        request.httpBody = try? JSONSerialization.data(withJSONObject: body)
        return request
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Server data changed by the endpoint the request targets.
    /// EFFECTS: Sends the request. Returns the reply body on a 2xx status. Otherwise returns an APIError with
    ///          the server's detail and status, or "Couldn't reach the server." if request is nil or fails.
    private func send(_ request: URLRequest?) async -> Result<Data, APIError> {
        guard let request, let reply = try? await URLSession.shared.data(for: request),
              let status = (reply.1 as? HTTPURLResponse)?.statusCode else { return .failure(APIError("Couldn't reach the server.")) }
        return (200..<300).contains(status) ? .success(reply.0) : .failure(Self.failure(in: reply.0, status: status))
    }

    /// REQUIRES: Signed in (userID and ticket set); args holds only JSON-serializable values.
    /// MODIFIES: Server data changed by the endpoint at path; session state (endSession) on a 401 reply.
    /// EFFECTS: Sends user_id and args to path with the bearer ticket. Returns the reply body or an APIError.
    ///          Returns "Sign in again." without sending if signed out. A 401 reply ends the session.
    private func post(_ path: String, _ args: [String: Any], timeout: TimeInterval = 60) async -> Result<Data, APIError> {
        guard let userID, ticket != nil else { return .failure(APIError("Sign in again.")) }
        let result = await send(request(path, ["user_id": userID, "args": args], timeout: timeout))
        // A rejected ticket means the session ended (expired, or replaced by a login elsewhere), so return to sign-in.
        if result.failure?.status == 401 { endSession(notice: "Your session ended. Sign in again.") }
        return result
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns an APIError carrying status and the "detail" message in body. Uses "Something went
    ///          wrong. Try again." if body is not a JSON error reply.
    static func failure(in body: Data, status: Int?) -> APIError {
        APIError((try? decoder.decode(ErrorReply.self, from: body).detail) ?? "Something went wrong. Try again.", status: status)
    }

    /// REQUIRES: Signed in; the reply of path decodes as Output.
    /// MODIFIES: Server data changed by the endpoint at path; session state (endSession) on a 401 reply.
    /// EFFECTS: Calls path with args through post and returns the reply decoded as Output. Returns the
    ///          APIError from post, or "The server's reply couldn't be read." if decoding fails.
    func read<Output: Decodable>(_ path: String, _ args: [String: Any] = [:]) async -> Result<Output, APIError> {
        await post(path, args).flatMap { body in
            Result { try Self.decoder.decode(Output.self, from: body) }.mapError { _ in APIError("The server's reply couldn't be read.") }
        }
    }

    /// REQUIRES: Signed in; args holds only JSON-serializable values.
    /// MODIFIES: Server data changed by the endpoint at path; session state (endSession) on a 401 reply.
    /// EFFECTS: Calls path with args through post and discards the reply body. Returns nil on success and
    ///          the APIError on failure.
    func change(_ path: String, _ args: [String: Any], timeout: TimeInterval = 60) async -> APIError? {
        await post(path, args, timeout: timeout).failure
    }

    /// REQUIRES: currentOrgID is set; if it is nil, org_id 0 is sent.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns a copy of args with "org_id" set to currentOrgID, replacing any "org_id" in args.
    func inOrg(_ args: [String: Any]) -> [String: Any] {
        args.merging(["org_id": currentOrgID ?? 0]) { $1 }
    }

    // MARK: Session

    /// REQUIRES: server is the base URL of a running server; the fields meet the server's account rules.
    /// MODIFIES: server; the new account on the server (users/create); everything signIn modifies.
    /// EFFECTS: Creates the account, then signs in with the same credentials through signIn. Returns nil on
    ///          success, or the APIError from account creation or from signIn.
    // Account creation and login are the only calls without a ticket, so they send args alone.
    func createAccount(server: String, userName: String, firstName: String, lastName: String, password: String) async -> APIError? {
        self.server = server.trimmingCharacters(in: .whitespacesAndNewlines)
        let args = ["user_name": userName, "first_name": firstName, "last_name": lastName, "password": password]
        if let error = await send(request("users/create", ["args": args])).failure { return error }
        return await signIn(server: server, userName: userName, password: password)
    }

    /// REQUIRES: server is the base URL of a running server; userName and password match an existing account.
    /// MODIFIES: server, ticket, userID, zoomConnected, calendarSyncOn, calendarID, memberships, currentOrgID,
    ///           seenAssignments, sessionNotice, isSignedIn; the login ticket issued by users/login;
    ///           endSession's state.
    /// EFFECTS: Logs in, stores the user ID and ticket, loads memberships and selects the first as the
    ///          current organization (nil if none). Returns nil on success. If login fails, returns its
    ///          APIError. If loading memberships fails, ends the session and returns that APIError.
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
        loadCalendarChoice()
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

    /// REQUIRES: Nothing. If signed out, the logout request is skipped and the local session still ends.
    /// MODIFIES: The server session (users/logout); the session state endSession resets.
    /// EFFECTS: Sends users/logout, ignores its result, then ends the session with no notice.
    func signOut() async {
        _ = await post("users/logout", [:])
        endSession(notice: nil)
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: sessionNotice, ticket, zoomConnected, calendarSyncOn, calendarID, isSignedIn, userID,
    ///           currentOrgID, memberships, roster, meetings, todoTasks, completedTasks, chat, chatNotice.
    /// EFFECTS: Sets sessionNotice to notice and clears the ticket, user, organization data and chat. Sets
    ///          isSignedIn to false, which brings back WelcomeScreen. Sends nothing to the server.
    func endSession(notice: String?) {
        sessionNotice = notice
        ticket = nil
        zoomConnected = false
        calendarSyncOn = false
        calendarID = nil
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

    // MARK: Account

    /// REQUIRES: Signed in.
    /// MODIFIES: The user's account on the server (users/delete); on success, the events this app made on the
    ///           device calendar and the state endSession resets.
    /// EFFECTS: Deletes the account. On success removes the calendar events, ends the session with no notice
    ///          and returns nil. On failure keeps the session and returns the APIError.
    func deleteAccount() async -> APIError? {
        if let error = await change("users/delete", [:]) { return error }
        removeCalendarEvents()
        endSession(notice: nil)
        return nil
    }
}
