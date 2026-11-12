import SwiftUI

/// REQUIRES: AppModel in the environment; task is passed in. showsState defaults to false.
/// MODIFIES: Nothing.
/// EFFECTS: Shows the task name with a "For you" tag when model.isNewToMe(task), a line with the state (if
/// showsState) and the due day ("Due" or "Overdue"), the assignees' short names, and an Executives only tag.
struct TaskRow: View {
    @Environment(AppModel.self) private var model
    let task: TaskItem
    var showsState = false

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns true if the task is Todo and its due date is before the start of today, else false.
    private var isOverdue: Bool {
        task.state == .todo && (task.due.map { $0 < Calendar.current.startOfDay(for: .now) } ?? false)
    }
    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns "Overdue <day>" or "Due <day>" for the due date, or nil if the task has no due date.
    private var dueText: String? {
        task.due.map { (isOverdue ? "Overdue " : "Due ") + $0.shortDay }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 3) {
            HStack(spacing: 8) {
                Text(task.name).font(.bodyStrong).foregroundStyle(Color.textPrimary)
                if model.isNewToMe(task) { TagLabel(title: "For you") }
            }
            HStack(spacing: 5) {
                if showsState {
                    Image(systemName: task.state == .completed ? "checkmark.circle.fill" : "circle")
                        .font(.caption)
                        .foregroundStyle(Color.textSecondary)
                }
                if showsState {
                    Text(task.state.rawValue + (dueText == nil ? "" : " ·")).font(.metaRegular).foregroundStyle(Color.textSecondary)
                }
                if let dueText {
                    Text(dueText).font(.metaRegular).foregroundStyle(isOverdue ? Color.textDanger : Color.textSecondary)
                }
            }
            HStack(spacing: 7) {
                Text(task.assignees.isEmpty ? "No one assigned" : model.shortNames(task.assignees))
                    .font(.caption)
                    .foregroundStyle(Color.textSecondary)
                if task.audience == .executives { TagLabel(title: Audience.executives.rawValue) }
            }
        }
        .padding(.vertical, 2)
    }
}
