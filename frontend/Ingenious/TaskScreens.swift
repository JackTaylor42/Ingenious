import SwiftUI

struct TasksScreen: View {
    @Environment(AppModel.self) private var model
    @State private var todoOpen = true
    @State private var completedOpen = false
    @State private var creating = false
    @State private var failure: String?

    var body: some View {
        @Bindable var model = model
        List {
            if let failure { FailureLine(detail: failure) }
            Picker("Scope", selection: $model.tasksMine) {
                Text("All tasks").tag(false)
                Text("My tasks").tag(true)
            }
            .pickerStyle(.segmented)
            .listRowSeparator(.hidden)

            if model.myPosition.canEdit {
                Button { creating = true } label: {
                    ValueRow(title: "New task", titleColor: .textAccent, note: "Add a task by hand.")
                }
            }

            group("Todo", model.todoTasks, isOpen: $todoOpen)
            group("Completed", model.completedTasks, isOpen: $completedOpen)
        }
        .listStyle(.plain)
        .refreshable { failure = await model.loadTasks()?.detail }
        .onChange(of: model.tasksMine) {
            Task { failure = await model.loadTasks()?.detail }
        }
        .navigationTitle("Tasks")
        .navigationDestination(for: Int.self) { TaskDetailScreen(taskID: $0) }
        .sheet(isPresented: $creating) { CreateTaskSheet() }
    }

    @ViewBuilder
    private func group(_ title: String, _ tasks: [TaskItem], isOpen: Binding<Bool>) -> some View {
        if tasks.isEmpty {
            Text(title).font(.bodyStrong).foregroundStyle(Color.textPrimary)
            Text("None").font(.bodyRegular).foregroundStyle(Color.textSecondary)
        } else {
            Button {
                isOpen.wrappedValue.toggle()
            } label: {
                HStack {
                    Text(title).font(.bodyStrong).foregroundStyle(Color.textPrimary)
                    Spacer()
                    Text("\(tasks.count)").font(.bodyRegular).foregroundStyle(Color.textSecondary)
                    Image(systemName: isOpen.wrappedValue ? "chevron.up" : "chevron.down")
                        .font(.footnote.weight(.semibold))
                        .foregroundStyle(Color.iconChevron)
                }
            }
            if isOpen.wrappedValue {
                ForEach(tasks) { task in
                    NavigationLink(value: task.id) { TaskRow(task: task) }
                }
            }
        }
    }
}

private enum TaskSheet: String, Identifiable {
    case overview, toDos, due, assign, audience
    var id: Self { self }
}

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

    private func reload() async -> APIError? {
        let result = await model.readTask(taskID)
        if case let .success(task) = result { self.task = task }
        return result.failure
    }

    private func change(_ endpoint: String, _ fields: [String: Any]) {
        Task {
            failure = await model.changeTask(taskID, endpoint, fields)?.detail
            if failure == nil { failure = await reload()?.detail }
        }
    }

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

    private func editButton(_ title: String, _ kind: TaskSheet) -> some View {
        Button(title) { sheet = kind }.font(.bodyStrong).buttonStyle(.borderless)
    }
}

// A sheet with Cancel, a title and one confirming action, matching every edit screen.
struct EditSheet<Content: View>: View {
    @Environment(\.dismiss) private var dismiss
    let title: String
    var action = "Save"
    let canSubmit: Bool
    let failure: String?
    let submit: () async -> Bool
    @ViewBuilder var content: Content
    @State private var isSubmitting = false

    var body: some View {
        NavigationStack {
            Form {
                if let failure { FailureLine(detail: failure) }
                content
            }
            .navigationTitle(title)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Cancel") { dismiss() } }
                ToolbarItem(placement: .confirmationAction) {
                    Button(action) {
                        isSubmitting = true
                        Task {
                            if await submit() { dismiss() }
                            isSubmitting = false
                        }
                    }
                    .disabled(!canSubmit || isSubmitting)
                }
            }
        }
    }
}

struct CreateTaskSheet: View {
    @Environment(AppModel.self) private var model
    @State private var name = ""
    @State private var audience = Audience.everyone
    @State private var overview = ""
    @State private var hasDue = false
    @State private var due = Date.now
    @State private var toDos: [String] = []
    @State private var newToDo = ""
    @State private var assignees: Set<Int> = []
    @State private var failure: String?

    var body: some View {
        EditSheet(title: "New task", action: "Create", canSubmit: !name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty, failure: failure) {
            failure = await model.createTask(name: name, audience: audience, overview: overview, due: hasDue ? due : nil, toDos: toDos, assignees: Array(assignees))?.detail
            return failure == nil
        } content: {
            Section("Name") { TextField("What needs to happen?", text: $name) }
            Picker("Who can see this", selection: $audience) {
                ForEach(Audience.allCases) { Text($0.rawValue).tag($0) }
            }
            .pickerStyle(.segmented)
            Section("Overview") {
                TextField("Optional", text: $overview, axis: .vertical).lineLimit(3...6)
            }
            Section {
                Toggle("Due date", isOn: $hasDue)
                if hasDue { DatePicker("Date", selection: $due, displayedComponents: .date) }
            }
            Section("To-dos") {
                ForEach(toDos, id: \.self) { Text($0) }
                    .onDelete { toDos.remove(atOffsets: $0) }
                HStack {
                    TextField("Add a to-do", text: $newToDo)
                    Button("Add") {
                        toDos.append(newToDo)
                        newToDo = ""
                    }
                    .disabled(newToDo.trimmingCharacters(in: .whitespaces).isEmpty)
                }
            }
            Section("People") {
                ForEach(model.roster, id: \.person.id) { entry in
                    Button {
                        if assignees.remove(entry.person.id) == nil { assignees.insert(entry.person.id) }
                    } label: {
                        HStack {
                            ValueRow(title: entry.person.fullName, value: entry.position.rawValue)
                            if assignees.contains(entry.person.id) { Image(systemName: "checkmark") }
                        }
                    }
                }
            }
        }
    }
}

struct OverviewSheet: View {
    @Environment(AppModel.self) private var model
    let task: TaskItem
    @State private var overview: String
    @State private var failure: String?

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

struct ToDosSheet: View {
    @Environment(AppModel.self) private var model
    let task: TaskItem
    @State private var toDos: [String]
    @State private var newToDo = ""
    @State private var failure: String?

    init(task: TaskItem) {
        self.task = task
        _toDos = State(initialValue: task.toDos)
    }

    var body: some View {
        EditSheet(title: "To-dos", canSubmit: toDos != task.toDos, failure: failure) {
            failure = await model.changeTask(task.id, "to-dos", ["to_dos": toDos])?.detail
            return failure == nil
        } content: {
            Section(task.name) {
                ForEach(toDos, id: \.self) { Text($0) }
                    .onDelete { toDos.remove(atOffsets: $0) }
                    .onMove { toDos.move(fromOffsets: $0, toOffset: $1) }
                HStack {
                    TextField("Add a to-do", text: $newToDo)
                    Button("Add") {
                        toDos.append(newToDo)
                        newToDo = ""
                    }
                    .disabled(newToDo.trimmingCharacters(in: .whitespaces).isEmpty)
                }
            }
        }
    }
}

struct DueDateSheet: View {
    @Environment(AppModel.self) private var model
    let task: TaskItem
    @State private var due: Date?
    @State private var failure: String?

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

struct AssignSheet: View {
    @Environment(AppModel.self) private var model
    let task: TaskItem
    @State private var assigned: Set<Int>
    @State private var failure: String?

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

struct HistoryScreen: View {
    @Environment(AppModel.self) private var model
    let taskID: Int
    let taskName: String
    @State private var history: [Snapshot] = []
    @State private var expanded: Set<Int> = []

    var body: some View {
        LoadGate(load: reload) {
            // The API lists the newest snapshot first, so each entry's previous state is the one after it.
            List {
                Text(taskName).font(.titleSmall).foregroundStyle(Color.textPrimary)
                    .listRowSeparator(.hidden)
                ForEach(Array(history.enumerated()), id: \.element.id) { index, entry in
                    entryRow(entry, previous: history.indices.contains(index + 1) ? history[index + 1] : nil, isCurrent: index == 0)
                }
            }
            .listStyle(.plain)
        }
        .navigationTitle("History")
        .navigationBarTitleDisplayMode(.inline)
    }

    private func reload() async -> APIError? {
        let result = await model.taskHistory(taskID)
        if case let .success(history) = result { self.history = history }
        return result.failure
    }

    private func entryRow(_ entry: Snapshot, previous: Snapshot?, isCurrent: Bool) -> some View {
        Button {
            if expanded.remove(entry.id) == nil { expanded.insert(entry.id) }
        } label: {
            VStack(alignment: .leading, spacing: 3) {
                HStack {
                    VStack(alignment: .leading, spacing: 3) {
                        if let previous {
                            ForEach(changes(from: previous, to: entry), id: \.self) {
                                Text($0).font(.bodyStrong).foregroundStyle(Color.textPrimary)
                            }
                        } else {
                            Text("Created: \(entry.recorded.shortDay)").font(.emphasisCreated).foregroundStyle(Color.textPrimary)
                            Text(createdSummary(entry)).font(.bodyStrong).foregroundStyle(Color.textPrimary)
                        }
                    }
                    Spacer()
                    Image(systemName: expanded.contains(entry.id) ? "chevron.up" : "chevron.down")
                        .font(.footnote.weight(.semibold))
                        .foregroundStyle(Color.iconChevron)
                }
                HStack(spacing: 8) {
                    Text(source(entry)).font(.caption).foregroundStyle(Color.textSecondary)
                    if isCurrent { TagLabel(title: "Current") }
                }
                if expanded.contains(entry.id) { details(entry).padding(.top, 8) }
            }
        }
    }

    private func createdSummary(_ entry: Snapshot) -> String {
        let due = entry.due.map { "Due: \($0.shortDay)" }
        let people = entry.assignees.isEmpty ? nil : "People: \(model.shortNames(entry.assignees))"
        return ([entry.state.rawValue, due, people].compactMap(\.self)).joined(separator: " · ")
    }

    private func source(_ entry: Snapshot) -> String {
        let day = entry.recorded.shortDay
        if let editor = entry.editor { return "Edited by \(editor.fullName) · \(day)" }
        return "\(entry.meetingTitle ?? "From a meeting") · \(day)"
    }

    private func changes(from old: Snapshot, to new: Snapshot) -> [String] {
        var lines: [String] = []
        if old.name != new.name { lines.append("Name: \(new.name)") }
        if old.state != new.state { lines.append("State: \(old.state.rawValue) → \(new.state.rawValue)") }
        if old.overview != new.overview { lines.append("Overview updated") }
        if old.due != new.due { lines.append("Due date: \(old.due?.shortDay ?? "None") → \(new.due?.shortDay ?? "None")") }
        if old.toDos != new.toDos { lines.append("To-dos updated") }
        if old.audience != new.audience { lines.append("Who can see this: \(new.audience.rawValue)") }
        if Set(old.assignees.map(\.id)) != Set(new.assignees.map(\.id)) {
            lines.append("People: \(new.assignees.isEmpty ? "No one" : model.shortNames(new.assignees))")
        }
        return lines.isEmpty ? ["No changes"] : lines
    }

    private func details(_ entry: Snapshot) -> some View {
        let fields: [(String, String)] = [
            ("State", entry.state.rawValue),
            ("Overview", entry.overview.isEmpty ? "None" : entry.overview),
            ("Due date", entry.due?.shortDay ?? "None"),
            ("To-dos", entry.toDos.isEmpty ? "None" : entry.toDos.joined(separator: "\n")),
            ("People", entry.assignees.isEmpty ? "No one" : model.names(entry.assignees)),
        ]
        return VStack(alignment: .leading, spacing: 6) {
            ForEach(fields, id: \.0) { field in
                VStack(alignment: .leading, spacing: 1) {
                    Text(field.0).font(.labelSection).foregroundStyle(Color.textSecondary)
                    Text(field.1).font(.metaRegular).foregroundStyle(Color.textPrimary).multilineTextAlignment(.leading)
                }
            }
        }
    }
}
