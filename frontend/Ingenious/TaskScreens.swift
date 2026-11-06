import SwiftUI

struct TasksScreen: View {
    @Environment(AppModel.self) private var model
    @State private var mine = false
    @State private var todoOpen = true
    @State private var completedOpen = false
    @State private var creating = false

    var body: some View {
        let groups = model.listedTasks(mine: mine)
        LoadGate {
            List {
                Picker("Scope", selection: $mine) {
                    Text("All tasks").tag(false)
                    Text("My tasks").tag(true)
                }
                .pickerStyle(.segmented)
                .listRowSeparator(.hidden)

                group("Todo", groups.todo, isOpen: $todoOpen)
                group("Completed", groups.completed, isOpen: $completedOpen)
            }
            .listStyle(.plain)
        }
        .navigationTitle("Tasks")
        .navigationDestination(for: Int.self) { TaskDetailScreen(taskID: $0) }
        .toolbar {
            if model.myPosition.canEdit {
                Button("New task", systemImage: "plus") { creating = true }
            }
        }
        .sheet(isPresented: $creating) { CreateTaskSheet() }
    }

    @ViewBuilder
    private func group(_ title: String, _ tasks: [OrgTask], isOpen: Binding<Bool>) -> some View {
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
    @State private var sheet: TaskSheet?
    @State private var confirmingDelete = false
    @State private var failure: String?

    var body: some View {
        if let task = model.task(taskID) {
            content(task)
                .onAppear { model.seenAssignments.insert(taskID) }
        } else {
            UnavailableScreen().navigationTitle("Task").navigationBarTitleDisplayMode(.inline)
        }
    }

    private func content(_ task: OrgTask) -> some View {
        let snapshot = task.current
        let canEdit = model.myPosition.canEdit
        return List {
            if let failure { FailureLine(detail: failure) }
            Text(snapshot.name).font(.titleSmall).foregroundStyle(Color.textPrimary)
                .listRowSeparator(.hidden)
            LabeledValue(label: "State", lines: [snapshot.state.rawValue]) {
                if canEdit {
                    Button(snapshot.state == .todo ? "Mark complete" : "Reopen") {
                        failure = model.edit(taskID) { $0.state = $0.state == .todo ? .completed : .todo }?.detail
                    }
                    .font(.bodyStrong).buttonStyle(.borderless)
                }
            }
            LabeledValue(label: "Due date", lines: [snapshot.due?.shortDay ?? "None"]) {
                if canEdit { editButton("Edit", .due) }
            }
            LabeledValue(label: "People", lines: [snapshot.assignees.isEmpty ? "No one" : model.names(snapshot.assignees)]) {
                if canEdit { editButton("Assign", .assign) }
            }
            LabeledValue(label: "Overview", lines: [snapshot.overview.isEmpty ? "None" : snapshot.overview]) {
                if canEdit { editButton("Edit", .overview) }
            }
            LabeledValue(label: "To-dos", lines: snapshot.toDos.isEmpty ? ["None"] : snapshot.toDos) {
                if canEdit { editButton("Edit", .toDos) }
            }
            NavigationLink {
                HistoryScreen(taskID: taskID)
            } label: {
                ValueRow(title: "History · \(task.history.count) \(task.history.count == 1 ? "entry" : "entries")")
            }
            if canEdit {
                Band(title: "Executive controls")
                Button {
                    sheet = .audience
                } label: {
                    ValueRow(title: "Who can see this", value: snapshot.audience.rawValue, titleColor: .textAccent)
                }
                Button { confirmingDelete = true } label: {
                    ValueRow(title: "Delete task", titleColor: .textDanger)
                }
            }
        }
        .listStyle(.plain)
        .navigationTitle("Task")
        .navigationBarTitleDisplayMode(.inline)
        .sheet(item: $sheet) { kind in
            switch kind {
            case .overview: OverviewSheet(taskID: taskID, snapshot: snapshot)
            case .toDos: ToDosSheet(taskID: taskID, snapshot: snapshot)
            case .due: DueDateSheet(taskID: taskID, snapshot: snapshot)
            case .assign: AssignSheet(taskID: taskID, snapshot: snapshot)
            case .audience: TaskAudienceSheet(taskID: taskID, snapshot: snapshot)
            }
        }
        .alert("Delete \(snapshot.name)?", isPresented: $confirmingDelete) {
            Button("Cancel", role: .cancel) {}
            Button("Delete", role: .destructive) {
                failure = model.deleteTask(taskID)?.detail
                if failure == nil { dismiss() }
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
    let submit: () -> Bool
    @ViewBuilder var content: Content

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
                        if submit() { dismiss() }
                    }
                    .disabled(!canSubmit)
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
    @State private var due = AppModel.today
    @State private var toDos: [String] = []
    @State private var newToDo = ""
    @State private var assignees: Set<Int> = []
    @State private var failure: String?

    var body: some View {
        EditSheet(title: "New task", action: "Create", canSubmit: !name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty, failure: failure) {
            let result = model.createTask(name: name, audience: audience, overview: overview, due: hasDue ? due : nil, toDos: toDos, assignees: Array(assignees))
            switch result {
            case .success: return true
            case let .failure(error):
                failure = error.detail
                return false
            }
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
                ForEach(model.roster(), id: \.person.id) { entry in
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
    let taskID: Int
    let snapshot: Snapshot
    @State private var overview: String
    @State private var failure: String?

    init(taskID: Int, snapshot: Snapshot) {
        self.taskID = taskID
        self.snapshot = snapshot
        _overview = State(initialValue: snapshot.overview)
    }

    var body: some View {
        EditSheet(title: "Overview", canSubmit: overview != snapshot.overview, failure: failure) {
            failure = model.edit(taskID) { $0.overview = overview }?.detail
            return failure == nil
        } content: {
            Section(snapshot.name) {
                TextField("Overview", text: $overview, axis: .vertical).lineLimit(5...12)
            }
        }
    }
}

struct ToDosSheet: View {
    @Environment(AppModel.self) private var model
    let taskID: Int
    let snapshot: Snapshot
    @State private var toDos: [String]
    @State private var newToDo = ""
    @State private var failure: String?

    init(taskID: Int, snapshot: Snapshot) {
        self.taskID = taskID
        self.snapshot = snapshot
        _toDos = State(initialValue: snapshot.toDos)
    }

    var body: some View {
        EditSheet(title: "To-dos", canSubmit: toDos != snapshot.toDos, failure: failure) {
            failure = model.edit(taskID) { $0.toDos = toDos }?.detail
            return failure == nil
        } content: {
            Section(snapshot.name) {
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
    let taskID: Int
    let snapshot: Snapshot
    @State private var due: Date?
    @State private var failure: String?

    init(taskID: Int, snapshot: Snapshot) {
        self.taskID = taskID
        self.snapshot = snapshot
        _due = State(initialValue: snapshot.due)
    }

    var body: some View {
        EditSheet(title: "Due date", canSubmit: due != snapshot.due, failure: failure) {
            failure = model.edit(taskID) { $0.due = due }?.detail
            return failure == nil
        } content: {
            Section(snapshot.name) {
                DatePicker("Due date", selection: Binding(get: { due ?? AppModel.today }, set: { due = $0 }), displayedComponents: .date)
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
    let taskID: Int
    let snapshot: Snapshot
    @State private var assigned: Set<Int>
    @State private var failure: String?

    init(taskID: Int, snapshot: Snapshot) {
        self.taskID = taskID
        self.snapshot = snapshot
        _assigned = State(initialValue: Set(snapshot.assignees))
    }

    var body: some View {
        let roster = model.roster()
        let unavailable = roster.filter { snapshot.audience == .executives && $0.position == .member && !assigned.contains($0.person.id) }
        let available = roster.filter { entry in !unavailable.contains { $0.person.id == entry.person.id } }
        EditSheet(title: "Assign people", canSubmit: assigned != Set(snapshot.assignees), failure: failure) {
            failure = model.edit(taskID) { $0.assignees = Array(assigned) }?.detail
            return failure == nil
        } content: {
            Section(snapshot.name) {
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
    @State private var expanded: Set<Int> = []

    var body: some View {
        if let task = model.task(taskID) {
            let entries = Array(task.history.enumerated()).reversed()
            List {
                Text(task.current.name).font(.titleSmall).foregroundStyle(Color.textPrimary)
                    .listRowSeparator(.hidden)
                ForEach(entries, id: \.element.id) { index, entry in
                    entryRow(entry, previous: index > 0 ? task.history[index - 1] : nil, isCurrent: index == task.history.count - 1)
                }
            }
            .listStyle(.plain)
            .navigationTitle("History")
            .navigationBarTitleDisplayMode(.inline)
        } else {
            UnavailableScreen()
        }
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
        if let editor = entry.editorID { return "Edited by \(model.person(editor).fullName) · \(day)" }
        return "\(model.meetingTitle(entry.meetingID) ?? "From a meeting") · \(day)"
    }

    private func changes(from old: Snapshot, to new: Snapshot) -> [String] {
        var lines: [String] = []
        if old.state != new.state { lines.append("State: \(old.state.rawValue) → \(new.state.rawValue)") }
        if old.overview != new.overview { lines.append("Overview updated") }
        if old.due != new.due { lines.append("Due date: \(old.due?.shortDay ?? "None") → \(new.due?.shortDay ?? "None")") }
        if old.toDos != new.toDos { lines.append("To-dos updated") }
        if old.audience != new.audience { lines.append("Who can see this: \(new.audience.rawValue)") }
        if Set(old.assignees) != Set(new.assignees) { lines.append("People: \(new.assignees.isEmpty ? "No one" : model.shortNames(new.assignees))") }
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
