import SwiftUI

/// REQUIRES: AppModel in the environment; task exists and the user can edit it (Executive or Leader).
/// MODIFIES: Server task overview via model.changeTask(task.id, "overview", ...); model task lists, meetings.
/// EFFECTS: Form with a text field for the overview. Save is enabled when it differs from task.overview;
/// the sheet dismisses on success, else shows the error.
struct OverviewSheet: View {
    @Environment(AppModel.self) private var model
    let task: TaskItem
    @State private var overview: String
    @State private var failure: String?

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Stores task and starts the overview field with task.overview.
    init(task: TaskItem) {
        self.task = task
        _overview = State(initialValue: task.overview)
    }

    var body: some View {
        EditSheet(title: "Overview", canSubmit: overview != task.overview, failure: failure) {
            failure = await model.changeTask(task.id, "overview", ["overview": overview])?.detail
            return failure == nil
        } content: {
            Section(task.name) {
                TextField("Overview", text: $overview, axis: .vertical).lineLimit(5...12)
            }
        }
    }
}

/// REQUIRES: AppModel in the environment; task exists and the user can edit it (Executive or Leader).
/// MODIFIES: Server task to-dos via model.changeTask(task.id, "to-dos", ...); model task lists, meetings.
/// EFFECTS: Form listing the to-dos as text fields to edit in place, with delete (swipe, or Edit), reorder
/// (Edit) and add. Save is enabled when the list without blank entries differs from task.toDos; it sends
/// that list, and the sheet dismisses on success, else shows the error.
struct ToDosSheet: View {
    @Environment(AppModel.self) private var model
    let task: TaskItem
    // Each row keeps its own id so editing, deleting or repeating a text never changes which row it is.
    @State private var toDos: [(id: UUID, text: String)]
    @State private var newToDo = ""
    @State private var failure: String?

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Stores task and starts the to-do list with task.toDos, one new row id per entry.
    init(task: TaskItem) {
        self.task = task
        _toDos = State(initialValue: task.toDos.map { (UUID(), $0) })
    }

    var body: some View {
        let submitted = toDos.map(\.text).filter { !$0.trimmingCharacters(in: .whitespaces).isEmpty }
        EditSheet(title: "To-dos", canSubmit: submitted != task.toDos, failure: failure) {
            failure = await model.changeTask(task.id, "to-dos", ["to_dos": submitted])?.detail
            return failure == nil
        } content: {
            Section {
                ForEach($toDos, id: \.id) { $toDo in TextField("To-do", text: $toDo.text) }
                    .onDelete { toDos.remove(atOffsets: $0) }
                    .onMove { toDos.move(fromOffsets: $0, toOffset: $1) }
                HStack {
                    TextField("Add a to-do", text: $newToDo)
                    Button("Add") {
                        toDos.append((UUID(), newToDo))
                        newToDo = ""
                    }
                    .disabled(newToDo.trimmingCharacters(in: .whitespaces).isEmpty)
                }
            } header: {
                // Rows move only in edit mode, which also shows their delete buttons; swiping a row deletes it too.
                HStack {
                    Text(task.name)
                    Spacer()
                    EditButton()
                }
            }
        }
    }
}

/// REQUIRES: AppModel in the environment; task exists and the user can edit it (Executive or Leader).
/// MODIFIES: Server task due date via model.changeTask(task.id, "due-date", ...); model task lists, meetings.
/// EFFECTS: Form with a graphical date picker and a Clear due date button. Save is enabled when the day
/// differs from task.due and sends due_date as YYYY-MM-DD, or null if cleared; dismisses on success.
struct DueDateSheet: View {
    @Environment(AppModel.self) private var model
    let task: TaskItem
    @State private var due: Date?
    @State private var failure: String?

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Stores task and starts the date picker with task.due (nil if the task has no due date).
    init(task: TaskItem) {
        self.task = task
        _due = State(initialValue: task.due)
    }

    var body: some View {
        EditSheet(title: "Due date", canSubmit: due?.apiDay != task.due?.apiDay, failure: failure) {
            failure = await model.changeTask(task.id, "due-date", ["due_date": due?.apiDay ?? NSNull()])?.detail
            return failure == nil
        } content: {
            Section(task.name) {
                DatePicker("Due date", selection: Binding(get: { due ?? .now }, set: { due = $0 }), displayedComponents: .date)
                    .datePickerStyle(.graphical)
                Button("Clear due date", role: .destructive) { due = nil }
                    .foregroundStyle(due == nil ? Color.textSecondary : Color.textDanger)
                    .disabled(due == nil)
            }
        }
    }
}

/// REQUIRES: AppModel in the environment, roster loaded; task exists and the user can edit it.
/// MODIFIES: Server task assignees via model.changeTask(task.id, "assignees", ...); task lists, meetings.
/// EFFECTS: Lists roster entries to toggle as assignees. On an Executives-only task, Members not selected
/// are listed under "Executives only" and cannot be chosen. Save sends "add" and "remove" ID lists when
/// the selection differs from task.assignees; the sheet dismisses on success.
struct AssignSheet: View {
    @Environment(AppModel.self) private var model
    let task: TaskItem
    @State private var assigned: Set<Int>
    @State private var failure: String?

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Stores task and starts the selection with the IDs of task.assignees.
    init(task: TaskItem) {
        self.task = task
        _assigned = State(initialValue: Set(task.assignees.map(\.id)))
    }

    var body: some View {
        let current = Set(task.assignees.map(\.id))
        let unavailable = model.roster.filter { task.audience == .executives && $0.position == .member && !assigned.contains($0.person.id) }
        let available = model.roster.filter { entry in !unavailable.contains { $0.person.id == entry.person.id } }
        EditSheet(title: "Assign people", canSubmit: assigned != current, failure: failure) {
            let fields = ["add": Array(assigned.subtracting(current)), "remove": Array(current.subtracting(assigned))]
            failure = await model.changeTask(task.id, "assignees", fields)?.detail
            return failure == nil
        } content: {
            Section(task.name) {
                ForEach(available, id: \.person.id) { entry in
                    Button {
                        if assigned.remove(entry.person.id) == nil { assigned.insert(entry.person.id) }
                    } label: {
                        HStack {
                            ValueRow(title: entry.person.fullName, value: entry.position.rawValue)
                            if assigned.contains(entry.person.id) { Image(systemName: "checkmark") }
                        }
                    }
                }
            }
            if !unavailable.isEmpty {
                Section("Executives only") {
                    ForEach(unavailable, id: \.person.id) { entry in
                        ValueRow(title: entry.person.fullName, value: entry.position.rawValue, titleColor: .textSecondary)
                    }
                }
            }
        }
    }
}
