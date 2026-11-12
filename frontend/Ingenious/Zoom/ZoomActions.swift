import Foundation

/// REQUIRES: Decodes from JSON of the form {"meetings": [...]}, each element decoding as a ZoomMeeting.
/// MODIFIES: Nothing.
/// EFFECTS: Reply body of zoom/meeting/check.
private nonisolated struct ZoomMeetingList: Decodable { let meetings: [ZoomMeeting] }
/// REQUIRES: Decodes from JSON of the form {"sessions": [...]}, each element decoding as a ZoomSession.
/// MODIFIES: Nothing.
/// EFFECTS: Reply body of zoom/meeting/sessions.
private nonisolated struct ZoomSessionList: Decodable { let sessions: [ZoomSession] }
/// REQUIRES: Decodes from JSON of the form {"meeting_id": Int}.
/// MODIFIES: Nothing.
/// EFFECTS: Reply body of zoom/meeting/add, which carries the new meeting's id. registerMeeting ignores it.
private nonisolated struct RegisteredMeeting: Decodable {
    let meetingID: Int
    enum CodingKeys: String, CodingKey { case meetingID = "meeting_id" }
}

/// REQUIRES: Nothing.
/// MODIFIES: Nothing directly; each member below lists its own.
/// EFFECTS: Adds the Zoom operations: authorization URL, connecting, finding and registering meetings,
/// listing sessions and fetching a session's summary. Each server call records whether Zoom is connected.
extension AppModel {
    // MARK: Zoom

    // The client ID is public by design; the secret and token exchange stay on the server.
    static let zoomClientID = "xGMURYwPRoe4u5jEkLeK4w"

    /// REQUIRES: Nothing; state should be a fresh value per sign-in attempt, for the caller to check.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns Zoom's /oauth/authorize URL with response_type=code, the client ID, state and
    /// redirect_uri server + "/oauth/zoom/callback". Returns nil if the URL cannot be built.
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

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the UserDefaults key "zoomConnected <server> <userID>", using 0 when there is no
    /// signed-in user.
    // The server has no connection-status API, so the app remembers what its own Zoom calls showed,
    // per server and account: success means connected, and only a 403 means Zoom must be connected again.
    var zoomConnectionKey: String { "zoomConnected \(server) \(userID ?? 0)" }

    /// REQUIRES: error is the outcome of a Zoom server call (nil for success).
    /// MODIFIES: zoomConnected and the UserDefaults entry at zoomConnectionKey.
    /// EFFECTS: Sets zoomConnected to true on success and false on a 403, and saves it.
    /// Any other error changes nothing.
    private func recordZoomAccess(_ error: APIError?) {
        guard error == nil || error?.needsZoomConnection == true else { return }
        zoomConnected = error == nil
        UserDefaults.standard.set(zoomConnected, forKey: zoomConnectionKey)
    }

    /// REQUIRES: Signed in; code is the authorization code Zoom returned from the sign-in.
    /// MODIFIES: Server data: the user's Zoom connection, through zoom/connect. zoomConnected and its
    /// UserDefaults entry.
    /// EFFECTS: Sends code to zoom/connect and records the outcome. Returns nil on success, else the error.
    func connectZoom(code: String) async -> APIError? {
        let error = await change("zoom/connect", ["code": code])
        recordZoomAccess(error)
        return error
    }

    /// REQUIRES: Signed in; zoomNumber is the meeting number from a Zoom invite.
    /// MODIFIES: zoomConnected and its UserDefaults entry, through recordZoomAccess.
    /// EFFECTS: Calls zoom/meeting/check. Returns the matching ZoomMeetings, or the APIError on failure.
    func findZoomMeetings(_ zoomNumber: Int) async -> Result<[ZoomMeeting], APIError> {
        let result: Result<ZoomMeetingList, APIError> = await read("zoom/meeting/check", ["zoom_number": zoomNumber])
        recordZoomAccess(result.failure)
        return result.map(\.meetings)
    }

    /// REQUIRES: Signed in as an executive or leader (Position.canEdit) with currentOrgID set; meeting comes
    /// from findZoomMeetings and title is non-empty.
    /// MODIFIES: Server data: adds the meeting to the organization through zoom/meeting/add. meetings,
    /// zoomConnected and its UserDefaults entry.
    /// EFFECTS: Registers meeting under title and audience, then reloads meetings. Returns the registration
    /// error, else the reload error, else nil.
    func registerMeeting(_ meeting: ZoomMeeting, title: String, audience: Audience) async -> APIError? {
        var args: [String: Any] = [
            "org_id": currentOrgID ?? 0, "meeting_visibility": audience.api, "title": title, "zoom_number": meeting.zoomNumber,
        ]
        args["occurrence_id"] = meeting.occurrenceID
        let result: Result<RegisteredMeeting, APIError> = await read("zoom/meeting/add", args)
        recordZoomAccess(result.failure)
        if let error = result.failure { return error }
        return await loadMeetings()
    }

    /// REQUIRES: Signed in; meetingID is the id of a registered meeting.
    /// MODIFIES: zoomConnected and its UserDefaults entry, through recordZoomAccess.
    /// EFFECTS: Calls zoom/meeting/sessions. Returns the meeting's ZoomSessions, or the APIError on failure.
    func zoomSessions(_ meetingID: Int) async -> Result<[ZoomSession], APIError> {
        let result: Result<ZoomSessionList, APIError> = await read("zoom/meeting/sessions", ["meeting_id": meetingID])
        recordZoomAccess(result.failure)
        return result.map(\.sessions)
    }

    /// REQUIRES: Signed in as an executive or leader (Position.canEdit) with currentOrgID set; meetingID is a
    /// registered meeting and session is the id of one of its ZoomSessions.
    /// MODIFIES: Server data: the meeting's Zoom session and saved Zoom summary, through
    /// zoom/meeting/transcript. meetings, zoomConnected and its UserDefaults entry.
    /// EFFECTS: Posts meetingID and session, then reloads meetings even if the post failed. Returns the post
    /// error, else the reload error, else nil.
    // A failed fetch after the session is linked still marks the meeting as happened, so the list reloads either way.
    func fetchZoomSummary(_ meetingID: Int, session: String) async -> APIError? {
        let error = await change("zoom/meeting/transcript", ["meeting_id": meetingID, "uuid": session])
        recordZoomAccess(error)
        let reloadError = await loadMeetings()
        return error ?? reloadError
    }
}
