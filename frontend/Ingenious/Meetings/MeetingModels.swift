import Foundation

/// REQUIRES: Decoded from the JSON string "pending", "ready" or "error".
/// MODIFIES: Nothing.
/// EFFECTS: State of a meeting's saved Zoom summary (transcript) or of its Ingenious summary:
///          not produced yet, produced, or failed.
nonisolated enum FileStatus: String, Decodable {
    case pending, ready, error
}

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: Where a meeting is in summary processing, as computed by Meeting.phase. The raw value is the
///          label StatusLine displays; `symbol` is the matching SF Symbol name.
enum MeetingPhase: String {
    case waiting = "Waiting", downloading = "Fetching", processing = "Needs summary", ready = "Ready", problem = "Problem"

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the SF Symbol name for this phase, for example "clock" for .waiting and
    ///          "checkmark.circle" for .ready.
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

/// REQUIRES: JSON object with "task_name", "assignees" (a list of Person) and an optional or null "due_date".
/// MODIFIES: Nothing.
/// EFFECTS: A task the summary left out because an executives-only meeting cannot assign it to a Member.
///          Holds its name, due date and intended assignees.
// A task the summary left out because an executives-only meeting can't assign it to an ordinary Member.
nonisolated struct SkippedTask: Hashable, Decodable {
    let name: String
    let due: Date?
    let assignees: [Person]

    enum CodingKeys: String, CodingKey { case name = "task_name", due = "due_date", assignees }
}

/// REQUIRES: JSON object with "meeting_id", "meeting_title", "meeting_time", "meeting_visibility",
///           "has_happened", "transcript_status", "summary_status", "registered_by"; summary fields optional.
/// MODIFIES: Nothing.
/// EFFECTS: One registered meeting. Only meetings/read fills topics, decisions, peopleMentioned, tasks,
///          the task counts and notApplied. `phase` derives the processing stage from the statuses.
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

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns .problem if a status is error, else .ready if the summary is ready, else .waiting if
    ///          the meeting has not happened, else .downloading if the transcript is pending, else .processing.
    var phase: MeetingPhase {
        if transcriptStatus == .error || summaryStatus == .error { return .problem }
        if summaryStatus == .ready { return .ready }
        if !hasHappened { return .waiting }
        return transcriptStatus == .pending ? .downloading : .processing
    }
}

/// REQUIRES: JSON object with "task_id", "task_name" and "removed_assignees" (a list of Person).
/// MODIFIES: Nothing.
/// EFFECTS: A linked task that a change of a meeting's audience would modify, with the assignees the
///          change would remove from it.
nonisolated struct VisibilityChange: Decodable {
    let taskID: Int
    let taskName: String
    let removedAssignees: [Person]

    enum CodingKeys: String, CodingKey { case taskID = "task_id", taskName = "task_name", removedAssignees = "removed_assignees" }
}
