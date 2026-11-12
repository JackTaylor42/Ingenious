import SwiftUI

/// REQUIRES: AppModel in the environment; hosted in a NavigationStack; a current organization selected.
/// MODIFIES: model.tasksMine; model.todoTasks and model.completedTasks (loadTasks). Presents CreateTaskSheet.
/// EFFECTS: Shows an All tasks / My tasks picker, a New task button for users who can edit (Executive or
/// Leader), and collapsible Todo and Completed groups of TaskRow links to TaskDetailScreen. Pull to refresh
/// and a scope change reload the tasks.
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

    /// REQUIRES: Nothing.
    /// MODIFIES: isOpen, toggled when the header button is tapped.
    /// EFFECTS: If tasks is empty, shows title with "None". Otherwise shows a header button with title and
    /// count that toggles isOpen, and while open one NavigationLink per task (value task.id) with a TaskRow.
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
