import SwiftUI

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: Names the edit sheet TaskDetailScreen presents: overview, toDos, due, assign or audience.
private enum TaskSheet: String, Identifiable {
    case overview, toDos, due, assign, audience
    var id: Self { self }
}

/// REQUIRES: AppModel in the environment; taskID names a task in the current organization.
/// MODIFIES: model.seenAssignments (adds taskID on appear); server task data for status changes and delete,
/// then the model's task lists and meetings reload. Presents the edit sheets and the delete alert.
/// EFFECTS: Loads and shows the task's name, state, due date, people, overview, to-dos and a History link.
/// Users who can edit (Executive or Leader) also get Mark complete or Reopen, edit buttons, audience, Delete.
struct TaskDetailScreen: View {
    @Environment(AppModel.self) private var model
    @Environment(\.dismiss) private var dismiss
    let taskID: Int
    @State private var task: TaskItem?
    @State private var sheet: TaskSheet?
    @State private var confirmingDelete = false
    @State private var failure: String?

    var body: some View {
        LoadGate(load: reload) {
            if let task { content(task) }
        }
        .navigationTitle("Task")
        .navigationBarTitleDisplayMode(.inline)
        .onAppear { model.seenAssignments.insert(taskID) }
    }

    /// REQUIRES: AppModel in the environment; taskID names an existing task.
    /// MODIFIES: The task state.
    /// EFFECTS: Calls model.readTask(taskID) and stores the task on success. Returns nil, or the APIError.
    private func reload() async -> APIError? {
        let result = await model.readTask(taskID)
        if case let .success(task) = result { self.task = task }
        return result.failure
    }

    /// REQUIRES: User can edit the task (Executive or Leader); endpoint and fields are valid for that route.
    /// MODIFIES: Server task data via model.changeTask; failure and task state; model task lists, meetings.
    /// EFFECTS: Starts a Task that calls model.changeTask(taskID, endpoint, fields) and sets failure to its
    /// message or nil. On success it reloads the task. Returns nothing.
    private func change(_ endpoint: String, _ fields: [String: Any]) {
        Task {
            failure = await model.changeTask(taskID, endpoint, fields)?.detail
            if failure == nil { failure = await reload()?.detail }
        }
    }

    /// REQUIRES: task is the loaded TaskItem for taskID.
    /// MODIFIES: sheet, confirmingDelete, failure; server task data on delete (tasks/delete).
    /// EFFECTS: Returns the task List: name, state, due date, people, overview, to-dos and History link, plus
    /// audience and delete rows if the user can edit. A confirmed delete dismisses the screen on success.
    private func content(_ task: TaskItem) -> some View {
        let canEdit = model.myPosition.canEdit
        return List {
            if let failure { FailureLine(detail: failure) }
            Text(task.name).font(.titleSmall).foregroundStyle(Color.textPrimary)
                .listRowSeparator(.hidden)
            LabeledValue(label: "State", lines: [task.state.rawValue]) {
                if canEdit {
                    Button(task.state == .todo ? "Mark complete" : "Reopen") {
                        change("status", ["status": task.state == .todo ? TaskState.completed.api : TaskState.todo.api])
                    }
                    .font(.bodyStrong).buttonStyle(.borderless)
                }
            }
            LabeledValue(label: "Due date", lines: [task.due?.shortDay ?? "None"]) {
                if canEdit { editButton("Edit", .due) }
            }
            LabeledValue(label: "People", lines: [task.assignees.isEmpty ? "No one" : model.names(task.assignees)]) {
                if canEdit { editButton("Assign", .assign) }
            }
            LabeledValue(label: "Overview", lines: [task.overview.isEmpty ? "None" : task.overview]) {
                if canEdit { editButton("Edit", .overview) }
            }
            LabeledValue(label: "To-dos", lines: task.toDos.isEmpty ? ["None"] : task.toDos) {
                if canEdit { editButton("Edit", .toDos) }
            }
            NavigationLink {
                HistoryScreen(taskID: taskID, taskName: task.name)
            } label: {
                ValueRow(title: "History · \(task.historyCount) \(task.historyCount == 1 ? "entry" : "entries")")
            }
            if canEdit {
                Band(title: "Executive controls")
                Button {
                    sheet = .audience
                } label: {
                    ValueRow(title: "Who can see this", value: (task.audience ?? .everyone).rawValue, titleColor: .textAccent)
                }
                Button { confirmingDelete = true } label: {
                    ValueRow(title: "Delete task", titleColor: .textDanger)
                }
            }
        }
        .listStyle(.plain)
        .refreshable { failure = await reload()?.detail }
        .sheet(item: $sheet, onDismiss: { Task { failure = await reload()?.detail } }) { kind in
            switch kind {
            case .overview: OverviewSheet(task: task)
            case .toDos: ToDosSheet(task: task)
            case .due: DueDateSheet(task: task)
            case .assign: AssignSheet(task: task)
            case .audience: TaskAudienceSheet(task: task)
            }
        }
        .alert("Delete \(task.name)?", isPresented: $confirmingDelete) {
            Button("Cancel", role: .cancel) {}
            Button("Delete", role: .destructive) {
                Task {
                    failure = await model.changeTask(taskID, "delete", [:])?.detail
                    if failure == nil { dismiss() }
                }
            }
        } message: {
            Text("This permanently deletes the task and its history. Meetings it came from stay.")
        }
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: sheet, set to kind when the button is tapped.
    /// EFFECTS: Returns a borderless button titled title that presents the edit sheet named by kind.
    private func editButton(_ title: String, _ kind: TaskSheet) -> some View {
        Button(title) { sheet = kind }.font(.bodyStrong).buttonStyle(.borderless)
    }
}
