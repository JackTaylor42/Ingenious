import Foundation

/// REQUIRES: Decodes from a JSON string; "complete" gives completed and any other string gives todo.
/// MODIFIES: Nothing.
/// EFFECTS: Whether a task is Todo or Completed. rawValue is the display text; api is the server's wording.
nonisolated enum TaskState: String, Decodable {
    case todo = "Todo", completed = "Completed"
    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns "complete" for completed and "incomplete" for todo.
    var api: String { self == .completed ? "complete" : "incomplete" }

    /// REQUIRES: The decoder holds a single JSON string.
    /// MODIFIES: Nothing.
    /// EFFECTS: Sets self to completed if the string is "complete", else to todo. Throws if not a string.
    init(from decoder: any Decoder) throws {
        self = try decoder.singleValueContainer().decode(String.self) == "complete" ? .completed : .todo
    }
}

/// REQUIRES: JSON object with task_id, task_name, status and assignees. task_visibility, due_date, overview,
/// to_dos and history_count may be absent.
/// MODIFIES: Nothing.
/// EFFECTS: One task as returned by tasks/list, tasks/read or a meeting's linked tasks. A missing overview
/// is "", missing to_dos is [], missing history_count is 0, and a missing audience or due date is nil.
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

    /// REQUIRES: The decoder holds a JSON object with the keys listed for TaskItem as required.
    /// MODIFIES: Nothing.
    /// EFFECTS: Fills every property from the object; an absent overview, to_dos or history_count becomes
    /// "", [] or 0.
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

/// REQUIRES: JSON object with task_history_id, task_history_ts, task_name, task_visibility, status, overview,
/// to_dos and assignees. due_date, meeting_id, meeting_title and editor may be absent.
/// MODIFIES: Nothing.
/// EFFECTS: One recorded version of a task from tasks/history: its name, audience, state, overview, due date,
/// to-dos and assignees, plus the editor and meeting fields when present.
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
        case id = "task_history_id", recorded = "task_history_ts", name = "task_name", audience = "task_visibility", state = "status"
        case overview, due = "due_date", toDos = "to_dos", meetingID = "meeting_id", meetingTitle = "meeting_title", editor, assignees
    }
}
