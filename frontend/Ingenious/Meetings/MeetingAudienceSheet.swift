import SwiftUI

/// REQUIRES: AppModel in the environment with a current organization selected; meeting is the one being
///           edited; caller is an Executive or Leader.
/// MODIFIES: Server: the meeting's visibility, and its linked tasks' visibility if the toggle is on.
///           AppModel: meetings, todoTasks, completedTasks, through setMeetingVisibility when Save is chosen.
/// EFFECTS: Form with an audience picker and an "apply to linked tasks" toggle; previews the tasks that would
///          change. Save is enabled if the audience differs, or the toggle is on and the preview is non-empty.
struct MeetingAudienceSheet: View {
    @Environment(AppModel.self) private var model
    let meeting: Meeting
    @State private var audience: Audience
    @State private var applyToLinked = false
    @State private var preview: [VisibilityChange] = []
    @State private var failure: String?

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Stores meeting and starts the audience picker at meeting.audience.
    init(meeting: Meeting) {
        self.meeting = meeting
        _audience = State(initialValue: meeting.audience)
    }

    var body: some View {
        EditSheet(title: "Who can see this?", canSubmit: audience != meeting.audience || (applyToLinked && !preview.isEmpty), failure: failure) {
            failure = await model.setMeetingVisibility(meeting.id, audience, applyToLinkedTasks: applyToLinked)?.detail
            return failure == nil
        } content: {
            Section(meeting.title) {
                Picker("Who can see this", selection: $audience) {
                    ForEach(Audience.allCases) { Text($0.rawValue).tag($0) }
                }
                .pickerStyle(.segmented)
                Toggle("Also apply to tasks linked to this meeting", isOn: $applyToLinked)
                    .font(.bodyRegular)
                if audience != meeting.audience {
                    Text(audience == .executives ? "Members will no longer see this meeting at all." : "Everyone in the organization will be able to read this meeting.")
                        .font(.metaRegular).foregroundStyle(Color.textSecondary)
                }
                if !applyToLinked {
                    Text("Tasks linked to this meeting keep who can see them.")
                        .font(.metaRegular).foregroundStyle(Color.textSecondary)
                }
            }
            if applyToLinked && !preview.isEmpty {
                Section("These tasks also change") {
                    ForEach(preview, id: \.taskID) { change in
                        ValueRow(
                            title: change.taskName,
                            note: change.removedAssignees.isEmpty ? "No one removed" : "Removes \(model.names(change.removedAssignees))"
                        )
                    }
                }
            }
        }
        .task(id: audience) {
            let result = await model.previewMeetingVisibility(meeting.id, audience)
            preview = (try? result.get()) ?? []
            failure = result.failure?.detail
        }
    }
}
