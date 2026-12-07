import Foundation

/// REQUIRES: JSON object with a "meetings" list of Meeting.
/// MODIFIES: Nothing.
/// EFFECTS: Reply body of meetings/list.
private nonisolated struct MeetingList: Decodable { let meetings: [Meeting] }
/// REQUIRES: JSON object with a "modified_tasks" list of VisibilityChange.
/// MODIFIES: Nothing.
/// EFFECTS: Reply body of meetings/visibility-preview.
private nonisolated struct MeetingPreview: Decodable {
    let modifiedTasks: [VisibilityChange]
    enum CodingKeys: String, CodingKey { case modifiedTasks = "modified_tasks" }
}

/// REQUIRES: Nothing.
/// MODIFIES: Nothing directly; each member lists its own. A 401 reply to any server call ends the session.
/// EFFECTS: Adds the meeting endpoints (list, read, visibility preview and change, delete, summary) and the
///          problem-meeting count to AppModel.
extension AppModel {
    /// REQUIRES: Signed in; a current organization is selected.
    /// MODIFIES: meetings, replaced only when the call succeeds; then the device calendar, if calendar sync is on.
    /// EFFECTS: Reads meetings/list for the current organization and syncs the meetings to the calendar.
    ///          Returns nil on success, else the APIError.
    @discardableResult
    func loadMeetings() async -> APIError? {
        let result: Result<MeetingList, APIError> = await read("meetings/list", inOrg([:]))
        return result.map {
            meetings = $0.meetings
            syncMeetingEvents()
        }.failure
    }

    // MARK: Meetings

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns how many meetings have phase .problem and were registered by the signed-in user.
    var myProblemMeetingCount: Int {
        meetings.filter { $0.phase == .problem && $0.registeredBy.id == userID }.count
    }

    /// REQUIRES: Signed in; a current organization is selected; id names an accessible meeting in it.
    /// MODIFIES: Nothing.
    /// EFFECTS: Reads meetings/read. Returns .success with the full Meeting, including its summary fields,
    ///          or .failure with the APIError.
    func readMeeting(_ id: Int) async -> Result<Meeting, APIError> {
        await read("meetings/read", inOrg(["meeting_id": id]))
    }

    /// REQUIRES: Signed in as an Executive or Leader; a current organization is selected;
    ///           id names a meeting in it.
    /// MODIFIES: Nothing. The server changes no meeting or task.
    /// EFFECTS: Reads meetings/visibility-preview for audience. Returns .success with the linked tasks that
    ///          would change (possibly empty), or .failure with the APIError.
    func previewMeetingVisibility(_ id: Int, _ audience: Audience) async -> Result<[VisibilityChange], APIError> {
        let result: Result<MeetingPreview, APIError> = await read("meetings/visibility-preview", inOrg(["meeting_id": id, "meeting_visibility": audience.api]))
        return result.map(\.modifiedTasks)
    }

    /// REQUIRES: Signed in as an Executive or Leader; a current organization is selected;
    ///           id names a meeting in it.
    /// MODIFIES: Server: the meeting's visibility, and its linked tasks' visibility if applyToLinkedTasks.
    ///           AppModel: meetings, todoTasks, completedTasks, replaced by the reloads that follow success.
    /// EFFECTS: Posts meetings/visibility, then reloads meetings and tasks. Returns nil on success, else
    ///          the first APIError from the change or the reloads. No reload happens if the change fails.
    func setMeetingVisibility(_ id: Int, _ audience: Audience, applyToLinkedTasks: Bool) async -> APIError? {
        let args: [String: Any] = ["meeting_id": id, "meeting_visibility": audience.api, "apply_to_linked_tasks": applyToLinkedTasks]
        if let error = await change("meetings/visibility", inOrg(args)) { return error }
        async let meetings = loadMeetings()
        async let tasks = loadTasks()
        return await [meetings, tasks].compactMap(\.self).first
    }

    /// REQUIRES: Signed in as an Executive or Leader; a current organization is selected;
    ///           id names a meeting in it.
    /// MODIFIES: Server: deletes the meeting record. AppModel: meetings, reloaded after success.
    /// EFFECTS: Posts meetings/delete; the meeting's tasks and task history stay. Then reloads meetings.
    ///          Returns nil on success, else the APIError from the delete or the reload.
    func deleteMeeting(_ id: Int) async -> APIError? {
        if let error = await change("meetings/delete", inOrg(["meeting_id": id])) { return error }
        return await loadMeetings()
    }

    /// REQUIRES: Signed in as an Executive or Leader of the meeting's organization; the meeting's
    ///           transcriptStatus is .ready and its summaryStatus is not .ready.
    /// MODIFIES: Server: the meeting's summary status and, on success, the tasks the summary creates.
    ///           AppModel: meetings, todoTasks, completedTasks.
    /// EFFECTS: Posts meetings/summary with the device time zone, then reloads meetings and tasks even if the
    ///          extraction failed. Returns nil on success, else the first APIError among the three calls.
    // Extraction runs the model under the server's 120-second budget before it answers. A failure still
    // records an error status, so the lists reload either way.
    func createSummary(_ meetingID: Int) async -> APIError? {
        // Relative deadlines like "by Friday" resolve against the meeting's date where the user is.
        let error = await change("meetings/summary", ["meeting_id": meetingID, "timezone": TimeZone.current.identifier], timeout: 150)
        async let meetings = loadMeetings()
        async let tasks = loadTasks()
        return await [error, meetings, tasks].compactMap(\.self).first
    }
}
