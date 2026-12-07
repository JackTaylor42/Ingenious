import Foundation

/// REQUIRES: JSON object with a "history" array of Snapshot objects.
/// MODIFIES: Nothing.
/// EFFECTS: Reply body of tasks/history; history holds the snapshots in the order the server sent them.
private nonisolated struct TaskHistory: Decodable { let history: [Snapshot] }
/// REQUIRES: JSON object with "completed_tasks" and "incompleted_tasks" arrays of TaskItem objects.
/// MODIFIES: Nothing.
/// EFFECTS: Reply body of tasks/list, split into the completed and the incomplete tasks.
private nonisolated struct TaskGroups: Decodable {
    let completed: [TaskItem]
    let incomplete: [TaskItem]
    enum CodingKeys: String, CodingKey { case completed = "completed_tasks", incomplete = "incompleted_tasks" }
}

/// REQUIRES: Nothing; each member lists its own preconditions.
/// MODIFIES: Nothing; each member lists what it changes.
/// EFFECTS: Adds the tasks API calls to AppModel (list, read, history, create, edit) and task helpers.
extension AppModel {
    /// REQUIRES: Signed in, with currentOrgID set to an organization the user belongs to.
    /// MODIFIES: todoTasks and completedTasks, only when the call succeeds; then the device calendar, if
    /// calendar sync is on.
    /// EFFECTS: Posts tasks/list with scope "mine" if tasksMine is true, else "all", and syncs the user's open
    /// tasks that have a due date to the calendar. Returns nil on success, else the APIError.
    @discardableResult
    func loadTasks() async -> APIError? {
        let result: Result<TaskGroups, APIError> = await read("tasks/list", inOrg(["scope": tasksMine ? "mine" : "all"]))
        return result.map {
            todoTasks = $0.incomplete
            completedTasks = $0.completed
            syncTaskEvents()
        }.failure
    }

    // MARK: Tasks

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns true if userID is in task.assignees and task.id is not in seenAssignments.
    func isNewToMe(_ task: TaskItem) -> Bool {
        task.assignees.contains { $0.id == userID } && !seenAssignments.contains(task.id)
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns how many tasks in todoTasks satisfy isNewToMe.
    var unseenAssignmentCount: Int { todoTasks.filter(isNewToMe).count }

    /// REQUIRES: Signed in, with currentOrgID set; id names a task in that organization.
    /// MODIFIES: Nothing.
    /// EFFECTS: Posts tasks/read for task id. Returns .success(TaskItem) or .failure(APIError).
    func readTask(_ id: Int) async -> Result<TaskItem, APIError> {
        await read("tasks/read", inOrg(["task_id": id]))
    }

    /// REQUIRES: Signed in, with currentOrgID set; id names a task in that organization.
    /// MODIFIES: Nothing.
    /// EFFECTS: Posts tasks/history for task id. Returns .success with the snapshots in the API's order
    /// (newest first), or .failure(APIError).
    func taskHistory(_ id: Int) async -> Result<[Snapshot], APIError> {
        let result: Result<TaskHistory, APIError> = await read("tasks/history", inOrg(["task_id": id]))
        return result.map(\.history)
    }

    /// REQUIRES: Signed in, with currentOrgID set; the user's position canEdit (Executive or Leader); name is
    /// non-empty; assignees are user IDs.
    /// MODIFIES: Server task data via tasks/create; todoTasks and completedTasks through loadTasks.
    /// EFFECTS: Creates a task with the given fields (due sent as YYYY-MM-DD, or null), then reloads the task
    /// lists. Returns nil on success, the create error if creation fails, else the reload error.
    func createTask(name: String, audience: Audience, overview: String, due: Date?, toDos: [String], assignees: [Int]) async -> APIError? {
        let args: [String: Any] = [
            "task_name": name, "task_visibility": audience.api, "overview": overview,
            "due_date": due?.apiDay ?? NSNull(), "to_dos": toDos, "assignee_ids": assignees,
        ]
        if let error = await change("tasks/create", inOrg(args)) { return error }
        return await loadTasks()
    }

    /// REQUIRES: Signed in, with currentOrgID set; id names an existing task; endpoint is a tasks/ route name
    /// (for example "status" or "delete") and fields are its arguments; the user holds the needed role.
    /// MODIFIES: Server task data via tasks/<endpoint>; meetings, todoTasks and completedTasks (reloads).
    /// EFFECTS: Posts tasks/<endpoint> with fields plus task_id, then reloads meetings and tasks. Returns
    /// nil on success, the change error if it fails, else the first reload error.
    // Every task edit names its endpoint and fields, then refreshes the lists that show the task.
    func changeTask(_ id: Int, _ endpoint: String, _ fields: [String: Any]) async -> APIError? {
        if let error = await change("tasks/\(endpoint)", inOrg(fields.merging(["task_id": id]) { $1 })) { return error }
        async let meetings = loadMeetings()
        async let tasks = loadTasks()
        return await [meetings, tasks].compactMap(\.self).first
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the task's assignees whose position in roster is Member. Assignees missing from
    /// roster are left out.
    func removedByRestricting(_ task: TaskItem) -> [Person] {
        task.assignees.filter { position(of: $0.id) == .member }
    }
}
