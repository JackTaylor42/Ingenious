import SwiftUI

/// REQUIRES: AppModel in the environment with a current organization selected; meetingID names one of its
///           meetings; hosted in a NavigationStack.
/// MODIFIES: Server: this meeting's summary, tasks, visibility, existence. AppModel: meetings, todoTasks,
///           completedTasks. Presents MeetingAudienceSheet, ZoomSummarySheet and a delete confirmation.
/// EFFECTS: Loads the meeting (readMeeting); shows its status, phase content and a processing details link.
///          Executives and Leaders can also get or create the summary, change the audience and delete.
struct MeetingDetailScreen: View {
    @Environment(AppModel.self) private var model
    @Environment(\.dismiss) private var dismiss
    let meetingID: Int
    @State private var meeting: Meeting?
    @State private var editingAudience = false
    @State private var fetchingSummary = false
    @State private var creatingSummary = false
    @State private var confirmingDelete = false
    @State private var failure: String?

    var body: some View {
        LoadGate(load: reload) {
            if let meeting { content(meeting) }
        }
        .navigationTitle("Meeting")
        .navigationBarTitleDisplayMode(.inline)
    }

    /// REQUIRES: A current organization is selected and meetingID names a meeting in it.
    /// MODIFIES: meeting, set only when the read succeeds.
    /// EFFECTS: Reads the meeting with readMeeting. Returns nil on success, else the APIError.
    private func reload() async -> APIError? {
        let result = await model.readMeeting(meetingID)
        if case let .success(meeting) = result { self.meeting = meeting }
        return result.failure
    }

    /// REQUIRES: Caller is an Executive or Leader; the transcript is ready and the summary is not ready.
    /// MODIFIES: creatingSummary, meeting, failure. Through model.createSummary: the meeting's summary
    ///           and tasks on the server, and meetings, todoTasks, completedTasks.
    /// EFFECTS: Creates the summary, then reloads the meeting even if creation failed. Sets failure to the
    ///          detail of the first error, or nil if neither call failed.
    private func createSummary() async {
        creatingSummary = true
        defer { creatingSummary = false }
        // A failed extraction still changes the meeting's status, so reload either way and keep the first error.
        let error = await model.createSummary(meetingID)
        let reloadError = await reload()
        failure = (error ?? reloadError)?.detail
    }

    /// REQUIRES: meeting is the value loaded for meetingID; AppModel in the environment.
    /// MODIFIES: failure and meeting (refresh, sheet dismissal). Deletes the meeting on the server when the
    ///           alert's Delete is chosen. Presents MeetingAudienceSheet, ZoomSummarySheet and that alert.
    /// EFFECTS: Returns the list: title, StatusLine, time, phaseContent and a Processing details link.
    ///          Executives and Leaders also get controls to open the sheets, create the summary or delete.
    private func content(_ meeting: Meeting) -> some View {
        List {
            if let failure { FailureLine(detail: failure) }
            VStack(alignment: .leading, spacing: 4) {
                Text(meeting.title).font(.titleMedium).foregroundStyle(Color.textPrimary)
                StatusLine(phase: meeting.phase)
                Text(meeting.time.dayAndTime).font(.caption).foregroundStyle(Color.textSecondary)
            }
            .listRowSeparator(.hidden)

            phaseContent(meeting)

            NavigationLink {
                ProcessingDetailsScreen(meeting: meeting)
            } label: {
                ValueRow(title: "Processing details")
            }

            if model.myPosition.canEdit {
                Band(title: "Executive controls")
                if meeting.summaryStatus != .ready {
                    Button { fetchingSummary = true } label: {
                        ValueRow(title: "Get Zoom summary", titleColor: .textAccent, note: "Choose the ended Zoom session for this meeting.")
                    }
                }
                if meeting.transcriptStatus == .ready && meeting.summaryStatus != .ready {
                    Button { Task { await createSummary() } } label: {
                        ValueRow(
                            title: creatingSummary ? "Creating summary…" : "Create summary",
                            titleColor: .textAccent,
                            note: creatingSummary ? "This can take up to two minutes." : "Turn Zoom's saved summary into topics, decisions and tasks."
                        )
                    }
                    .disabled(creatingSummary)
                }
                Button { editingAudience = true } label: {
                    ValueRow(title: "Who can see this", value: meeting.audience.rawValue, titleColor: .textAccent)
                }
                Button { confirmingDelete = true } label: {
                    ValueRow(title: "Delete meeting", titleColor: .textDanger)
                }
            }
        }
        .listStyle(.plain)
        .refreshable { failure = await reload()?.detail }
        .navigationDestination(for: OrgTaskLink.self) { TaskDetailScreen(taskID: $0.id) }
        .sheet(isPresented: $editingAudience, onDismiss: { Task { failure = await reload()?.detail } }) {
            MeetingAudienceSheet(meeting: meeting)
        }
        .sheet(isPresented: $fetchingSummary, onDismiss: { Task { failure = await reload()?.detail } }) {
            ZoomSummarySheet(meeting: meeting)
        }
        .alert("Delete \(meeting.title)?", isPresented: $confirmingDelete) {
            Button("Cancel", role: .cancel) {}
            Button("Delete", role: .destructive) {
                Task {
                    failure = await model.deleteMeeting(meetingID)?.detail
                    if failure == nil { dismiss() }
                }
            }
        } message: {
            Text("This permanently deletes the meeting record. Its tasks and their history stay.")
        }
    }

    /// REQUIRES: meeting comes from readMeeting, so its summary fields are filled.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the view for meeting.phase: a notice for waiting, processing and problem; a progress
    ///          bar while fetching or creating; when ready, the linked tasks and the summary sections.
    @ViewBuilder
    private func phaseContent(_ meeting: Meeting) -> some View {
        switch meeting.phase {
        case .waiting:
            Text("No summary yet. An executive can get its Zoom summary here once the meeting has ended.")
                .font(.metaRegular).foregroundStyle(Color.textPrimary)
        case .downloading:
            VStack(alignment: .leading, spacing: 8) {
                Text("Fetching Zoom's summary").font(.bodyStrong).foregroundStyle(Color.textPrimary)
                IndeterminateBar()
            }
        case .processing:
            if creatingSummary {
                VStack(alignment: .leading, spacing: 8) {
                    Text("Creating the summary").font(.bodyStrong).foregroundStyle(Color.textPrimary)
                    IndeterminateBar()
                }
            } else {
                Text("Zoom's summary is saved. Topics, decisions and tasks appear after an executive creates the summary.")
                    .font(.metaRegular).foregroundStyle(Color.textPrimary)
            }
        case .problem:
            VStack(alignment: .leading, spacing: 5) {
                Text(meeting.transcriptStatus == .error ? "Zoom's summary couldn't be fetched." : "Summary couldn't be created.").font(.bodyStrong).foregroundStyle(Color.textPrimary)
                Text(meeting.transcriptStatus == .error ? "An executive can try again with Get Zoom summary." : "An executive can try again with Create summary.").font(.metaRegular).foregroundStyle(Color.textPrimary)
            }
            .padding(16)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(Color.surfaceGrouped, in: .rect(cornerRadius: 12))
        case .ready:
            let linked = meeting.tasks ?? []
            if !linked.isEmpty {
                Band(title: "Tasks from this meeting")
                ForEach(linked) { task in
                    NavigationLink(value: OrgTaskLink(id: task.id)) { TaskRow(task: task, showsState: true) }
                }
            }
            summary("Decisions", meeting.decisions)
            summary("Topics", meeting.topics)
            summary("People mentioned", meeting.peopleMentioned?.map(\.fullName))
        }
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns a Band titled title, then one row per entry of lines, or the text
    ///          "This isn't available right now." when lines is nil.
    @ViewBuilder
    private func summary(_ title: String, _ lines: [String]?) -> some View {
        Band(title: title)
        if let lines {
            VStack(alignment: .leading, spacing: 6) {
                ForEach(lines, id: \.self) { Text($0).font(.bodyRegular).foregroundStyle(Color.textPrimary) }
            }
        } else {
            Text("This isn't available right now.").font(.metaRegular).foregroundStyle(Color.textSecondary)
        }
    }
}

/// REQUIRES: id is the ID of a task in the current organization.
/// MODIFIES: Nothing.
/// EFFECTS: Navigation value for a task linked to a meeting; MeetingDetailScreen maps it to TaskDetailScreen.
struct OrgTaskLink: Hashable {
    let id: Int
}
