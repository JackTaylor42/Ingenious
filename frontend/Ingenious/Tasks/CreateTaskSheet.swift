import SwiftUI

/// REQUIRES: AppModel in the environment, currentOrgID set, roster loaded; user is an Executive or Leader.
/// MODIFIES: Server task data via model.createTask; model.todoTasks and model.completedTasks (reload).
/// EFFECTS: Form for name, audience, overview, optional due date, to-dos and assignees from model.roster.
/// The to-dos are text fields to edit in place, with delete (swipe, or Edit) and add; blank ones are not
/// sent. Create needs a non-blank name; the sheet dismisses on success, else shows the error.
struct CreateTaskSheet: View {
    @Environment(AppModel.self) private var model
    @State private var name = ""
    @State private var audience = Audience.everyone
    @State private var overview = ""
    @State private var hasDue = false
    @State private var due = Date.now
    // Each row keeps its own id so editing, deleting or repeating a text never changes which row it is.
    @State private var toDos: [(id: UUID, text: String)] = []
    @State private var newToDo = ""
    @State private var assignees: Set<Int> = []
    @State private var failure: String?

    var body: some View {
        EditSheet(title: "New task", action: "Create", canSubmit: !name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty, failure: failure) {
            let submitted = toDos.map(\.text).filter { !$0.trimmingCharacters(in: .whitespaces).isEmpty }
            failure = await model.createTask(name: name, audience: audience, overview: overview, due: hasDue ? due : nil, toDos: submitted, assignees: Array(assignees))?.detail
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
            Section {
                ForEach($toDos, id: \.id) { $toDo in TextField("To-do", text: $toDo.text) }
                    .onDelete { toDos.remove(atOffsets: $0) }
                HStack {
                    TextField("Add a to-do", text: $newToDo)
                    Button("Add") {
                        toDos.append((UUID(), newToDo))
                        newToDo = ""
                    }
                    .disabled(newToDo.trimmingCharacters(in: .whitespaces).isEmpty)
                }
            } header: {
                // Edit shows the delete buttons; swiping a row deletes it too.
                HStack {
                    Text("To-dos")
                    Spacer()
                    EditButton()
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
