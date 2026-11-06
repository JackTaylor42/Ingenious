import SwiftUI

struct MeetingsScreen: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        let meetings = model.listedMeetings()
        LoadGate {
            List {
                if meetings.isEmpty {
                    Text("No meetings yet.").font(.bodyRegular).foregroundStyle(Color.textPrimary)
                }
                ForEach(meetings) { meeting in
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
        }
        .navigationTitle("Meetings")
        .navigationDestination(for: Int.self) { MeetingDetailScreen(meetingID: $0) }
    }
}

struct MeetingDetailScreen: View {
    @Environment(AppModel.self) private var model
    @Environment(\.dismiss) private var dismiss
    let meetingID: Int
    @State private var editingAudience = false
    @State private var confirmingDelete = false
    @State private var failure: String?

    var body: some View {
        if let meeting = model.meeting(meetingID) {
            content(meeting)
        } else {
            UnavailableScreen().navigationTitle("Meeting").navigationBarTitleDisplayMode(.inline)
        }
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
                ProcessingDetailsScreen(meetingID: meetingID)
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
        .navigationTitle("Meeting")
        .navigationBarTitleDisplayMode(.inline)
        .navigationDestination(for: OrgTaskLink.self) { TaskDetailScreen(taskID: $0.id) }
        .sheet(isPresented: $editingAudience) { MeetingAudienceSheet(meeting: meeting) }
        .alert("Delete \(meeting.title)?", isPresented: $confirmingDelete) {
            Button("Cancel", role: .cancel) {}
            Button("Delete", role: .destructive) {
                failure = model.deleteMeeting(meetingID)?.detail
                if failure == nil { dismiss() }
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
            let linked = model.linkedTasks(meeting.id)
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
    @Environment(AppModel.self) private var model
    let meetingID: Int

    var body: some View {
        if let meeting = model.meeting(meetingID) {
            List {
                VStack(alignment: .leading, spacing: 4) {
                    Text(meeting.title).font(.titleSmall).foregroundStyle(Color.textPrimary)
                    Text(meeting.time.dayAndTime).font(.caption).foregroundStyle(Color.textSecondary)
                }
                .listRowSeparator(.hidden)
                LabeledValue(label: "Transcript", lines: [transcriptText(meeting)]) { EmptyView() }
                LabeledValue(label: "Summary", lines: [summaryText(meeting)]) { EmptyView() }
                LabeledValue(label: "Tasks found", lines: ["\(meeting.tasksCreated) created, \(meeting.tasksUpdated) changed"]) { EmptyView() }
                LabeledValue(label: "Registered by", lines: [model.person(meeting.registeredBy).fullName]) { EmptyView() }
                Band(title: "Not applied")
                if let notApplied = meeting.notApplied {
                    if notApplied.isEmpty {
                        Text("None").font(.bodyRegular).foregroundStyle(Color.textSecondary)
                    }
                    ForEach(notApplied) { ValueRow(title: $0.taskName ?? "Not linked to a task", note: $0.message) }
                } else {
                    Text("This isn't available right now.").font(.metaRegular).foregroundStyle(Color.textSecondary)
                }
            }
            .listStyle(.plain)
            .navigationTitle("Processing details")
            .navigationBarTitleDisplayMode(.inline)
        } else {
            UnavailableScreen()
        }
    }

    private func transcriptText(_ meeting: Meeting) -> String {
        switch meeting.transcriptStatus {
        case .ready: "Stored"
        case .error: meeting.errorReason ?? "Failed"
        case .pending: meeting.hasHappened ? "Downloading" : "Not received yet"
        }
    }

    private func summaryText(_ meeting: Meeting) -> String {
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
    @State private var failure: String?

    init(meeting: Meeting) {
        self.meeting = meeting
        _audience = State(initialValue: meeting.audience)
    }

    var body: some View {
        let preview = model.visibilityPreview(meeting.id, audience)
        EditSheet(title: "Who can see this?", canSubmit: audience != meeting.audience || (applyToLinked && !preview.isEmpty), failure: failure) {
            failure = model.setMeetingAudience(meeting.id, audience, applyToLinkedTasks: applyToLinked)?.detail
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
                    ForEach(preview, id: \.task.id) { entry in
                        ValueRow(
                            title: entry.task.current.name,
                            note: entry.removed.isEmpty ? "No one removed" : "Removes \(model.names(entry.removed))"
                        )
                    }
                }
            }
        }
    }
}

struct TaskAudienceSheet: View {
    @Environment(AppModel.self) private var model
    let taskID: Int
    let snapshot: Snapshot
    @State private var audience: Audience
    @State private var failure: String?

    init(taskID: Int, snapshot: Snapshot) {
        self.taskID = taskID
        self.snapshot = snapshot
        _audience = State(initialValue: snapshot.audience)
    }

    var body: some View {
        let removed = audience == .executives ? model.removedByRestricting(snapshot) : []
        EditSheet(title: "Who can see this?", canSubmit: audience != snapshot.audience, failure: failure) {
            failure = model.setAudience(taskID, audience)?.detail
            return failure == nil
        } content: {
            Section(snapshot.name) {
                Picker("Who can see this", selection: $audience) {
                    ForEach(Audience.allCases) { Text($0.rawValue).tag($0) }
                }
                .pickerStyle(.segmented)
                if audience != snapshot.audience {
                    Text(consequence(removed)).font(.metaRegular).foregroundStyle(Color.textSecondary)
                }
            }
        }
    }

    private func consequence(_ removed: [Int]) -> String {
        switch audience {
        case .everyone: "Everyone in the organization will be able to read this task. People who were removed earlier are not put back."
        case .executives: (removed.isEmpty ? "No one will be removed." : "These members will be removed from this task: \(model.names(removed)).") + " The removal is recorded in the task's history."
        }
    }
}
