import SwiftUI

struct MeetingsScreen: View {
    @Environment(AppModel.self) private var model
    @State private var failure: String?

    var body: some View {
        List {
            if let failure { FailureLine(detail: failure) }
            if model.meetings.isEmpty {
                Text("No meetings yet.").font(.bodyRegular).foregroundStyle(Color.textPrimary)
            }
            ForEach(model.meetings) { meeting in
                NavigationLink(value: meeting.id) {
                    VStack(alignment: .leading, spacing: 3) {
                        Text(meeting.title).font(.bodyStrong).foregroundStyle(Color.textPrimary)
                        StatusLine(phase: meeting.phase)
                        HStack(spacing: 7) {
                            Text(meeting.time.dayAndTime).font(.caption).foregroundStyle(Color.textSecondary)
                            if meeting.audience == .executives { TagLabel(title: Audience.executives.rawValue) }
                        }
                    }
                    .padding(.vertical, 2)
                }
            }
        }
        .listStyle(.plain)
        .refreshable { failure = await model.loadMeetings()?.detail }
        .navigationTitle("Meetings")
        .navigationDestination(for: Int.self) { MeetingDetailScreen(meetingID: $0) }
    }
}

struct MeetingDetailScreen: View {
    @Environment(AppModel.self) private var model
    @Environment(\.dismiss) private var dismiss
    let meetingID: Int
    @State private var meeting: Meeting?
    @State private var editingAudience = false
    @State private var confirmingDelete = false
    @State private var failure: String?

    var body: some View {
        LoadGate(load: reload) {
            if let meeting { content(meeting) }
        }
        .navigationTitle("Meeting")
        .navigationBarTitleDisplayMode(.inline)
    }

    private func reload() async -> APIError? {
        let result = await model.readMeeting(meetingID)
        if case let .success(meeting) = result { self.meeting = meeting }
        return result.failure
    }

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

    @ViewBuilder
    private func phaseContent(_ meeting: Meeting) -> some View {
        switch meeting.phase {
        case .waiting:
            Text("No transcript yet. It appears here after the meeting has ended.")
                .font(.metaRegular).foregroundStyle(Color.textPrimary)
        case .downloading:
            VStack(alignment: .leading, spacing: 8) {
                Text("Downloading transcript").font(.bodyStrong).foregroundStyle(Color.textPrimary)
                IndeterminateBar()
                Text("If the download fails partway, it's cancelled and nothing is uploaded.")
                    .font(.caption).foregroundStyle(Color.textSecondary)
            }
        case .processing:
            VStack(alignment: .leading, spacing: 8) {
                Text("Reading the transcript").font(.bodyStrong).foregroundStyle(Color.textPrimary)
                IndeterminateBar()
            }
        case .problem:
            VStack(alignment: .leading, spacing: 5) {
                Text(meeting.transcriptStatus == .error ? "Transcript download cancelled." : "Summary couldn't be created.").font(.bodyStrong).foregroundStyle(Color.textPrimary)
                Text(meeting.errorReason ?? "This meeting couldn't be processed.").font(.metaRegular).foregroundStyle(Color.textPrimary)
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
            summary("People mentioned", meeting.peopleMentioned)
        }
    }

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

struct OrgTaskLink: Hashable {
    let id: Int
}

struct ProcessingDetailsScreen: View {
    let meeting: Meeting

    var body: some View {
        List {
            VStack(alignment: .leading, spacing: 4) {
                Text(meeting.title).font(.titleSmall).foregroundStyle(Color.textPrimary)
                Text(meeting.time.dayAndTime).font(.caption).foregroundStyle(Color.textSecondary)
            }
            .listRowSeparator(.hidden)
            LabeledValue(label: "Transcript", lines: [transcriptText]) { EmptyView() }
            LabeledValue(label: "Summary", lines: [summaryText]) { EmptyView() }
            LabeledValue(label: "Tasks found", lines: ["\(meeting.tasksCreated ?? 0) created, \(meeting.tasksUpdated ?? 0) changed"]) { EmptyView() }
            LabeledValue(label: "Registered by", lines: [meeting.registeredBy.fullName]) { EmptyView() }
            Band(title: "Not applied")
            if let notApplied = meeting.notApplied {
                if notApplied.isEmpty {
                    Text("None").font(.bodyRegular).foregroundStyle(Color.textSecondary)
                }
                ForEach(notApplied, id: \.self) { ValueRow(title: $0.taskName ?? "Not linked to a task", note: $0.message) }
            } else {
                Text("This isn't available right now.").font(.metaRegular).foregroundStyle(Color.textSecondary)
            }
        }
        .listStyle(.plain)
        .navigationTitle("Processing details")
        .navigationBarTitleDisplayMode(.inline)
    }

    private var transcriptText: String {
        switch meeting.transcriptStatus {
        case .ready: "Stored"
        case .error: meeting.errorReason ?? "Failed"
        case .pending: meeting.hasHappened ? "Downloading" : "Not received yet"
        }
    }

    private var summaryText: String {
        switch meeting.summaryStatus {
        case .ready: "Done"
        case .error: "Failed"
        case .pending: meeting.transcriptStatus == .ready ? "In progress" : "Not started"
        }
    }
}

struct MeetingAudienceSheet: View {
    @Environment(AppModel.self) private var model
    let meeting: Meeting
    @State private var audience: Audience
    @State private var applyToLinked = false
    @State private var preview: [VisibilityChange] = []
    @State private var failure: String?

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

struct TaskAudienceSheet: View {
    @Environment(AppModel.self) private var model
    let task: TaskItem
    @State private var audience: Audience
    @State private var failure: String?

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

    private func consequence(_ removed: [Person]) -> String {
        switch audience {
        case .everyone: "Everyone in the organization will be able to read this task. People who were removed earlier are not put back."
        case .executives: (removed.isEmpty ? "No one will be removed." : "These members will be removed from this task: \(model.names(removed)).") + " The removal is recorded in the task's history."
        }
    }
}
