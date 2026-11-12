import SwiftUI

/// REQUIRES: AppModel in the environment, roster loaded; task exists and the user can edit it
/// (TaskDetailScreen offers this sheet only to an Executive or Leader).
/// MODIFIES: Server task visibility via model.changeTask(task.id, "visibility", ...); task lists, meetings.
/// EFFECTS: Segmented picker for Everyone or Executives only, with consequence text once the choice differs
/// from task.audience. Save sends task_visibility and dismisses on success, else shows the error.
struct TaskAudienceSheet: View {
    @Environment(AppModel.self) private var model
    let task: TaskItem
    @State private var audience: Audience
    @State private var failure: String?

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Stores task and starts the picker with task.audience, or Everyone if it is nil.
    init(task: TaskItem) {
        self.task = task
        _audience = State(initialValue: task.audience ?? .everyone)
    }

    var body: some View {
        let removed = audience == .executives ? model.removedByRestricting(task) : []
        EditSheet(title: "Who can see this?", canSubmit: audience != task.audience, failure: failure) {
            failure = await model.changeTask(task.id, "visibility", ["task_visibility": audience.api])?.detail
            return failure == nil
        } content: {
            Section(task.name) {
                Picker("Who can see this", selection: $audience) {
                    ForEach(Audience.allCases) { Text($0.rawValue).tag($0) }
                }
                .pickerStyle(.segmented)
                if audience != task.audience {
                    Text(consequence(removed)).font(.metaRegular).foregroundStyle(Color.textSecondary)
                }
            }
        }
    }

    /// REQUIRES: removed holds the assignees that restricting the task would drop (removedByRestricting).
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the sentence for the selected audience. Everyone: all can read it, earlier removals
    /// stay. Executives only: names the members removed, or none, and says history records the removal.
    private func consequence(_ removed: [Person]) -> String {
        switch audience {
        case .everyone: "Everyone in the organization will be able to read this task. People who were removed earlier are not put back."
        case .executives: (removed.isEmpty ? "No one will be removed." : "These members will be removed from this task: \(model.names(removed)).") + " The removal is recorded in the task's history."
        }
    }
}
