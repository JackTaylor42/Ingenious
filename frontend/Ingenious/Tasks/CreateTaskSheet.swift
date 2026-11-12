import SwiftUI

/// REQUIRES: AppModel in the environment, currentOrgID set, roster loaded; user is an Executive or Leader.
/// MODIFIES: Server task data via model.createTask; model.todoTasks and model.completedTasks (reload).
/// EFFECTS: Form for name, audience, overview, optional due date, to-dos and assignees from model.roster.
/// Create needs a non-blank name; the sheet dismisses on success, else shows the error.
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
