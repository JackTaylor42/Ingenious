import SwiftUI

/// REQUIRES: meeting comes from readMeeting; else the counts show 0 and skipped tasks show as unavailable.
/// MODIFIES: Nothing.
/// EFFECTS: Read-only view of how the meeting was processed: Zoom summary and Ingenious summary status,
///          tasks created and changed, the registrant, and the tasks skipped in an executives-only meeting.
struct ProcessingDetailsScreen: View {
    let meeting: Meeting

    var body: some View {
        List {
            VStack(alignment: .leading, spacing: 4) {
                Text(meeting.title).font(.titleSmall).foregroundStyle(Color.textPrimary)
                Text(meeting.time.dayAndTime).font(.caption).foregroundStyle(Color.textSecondary)
            }
            .listRowSeparator(.hidden)
            LabeledValue(label: "Zoom summary", lines: [transcriptText]) { EmptyView() }
            LabeledValue(label: "Ingenious summary", lines: [summaryText]) { EmptyView() }
            LabeledValue(label: "Tasks found", lines: ["\(meeting.tasksCreated ?? 0) created, \(meeting.tasksUpdated ?? 0) changed"]) { EmptyView() }
            LabeledValue(label: "Registered by", lines: [meeting.registeredBy.fullName]) { EmptyView() }
            Band(title: "Skipped tasks")
            if let skipped = meeting.notApplied {
                Text("An executives-only meeting can't give tasks to Members, so tasks assigned to one weren't created.")
                    .font(.caption).foregroundStyle(Color.textSecondary)
                    .listRowSeparator(.hidden)
                if skipped.isEmpty {
                    Text("None").font(.bodyRegular).foregroundStyle(Color.textSecondary)
                }
                ForEach(skipped, id: \.self) { task in
                    let people = task.assignees.map(\.fullName).joined(separator: ", ")
                    ValueRow(title: task.name, note: ([people.isEmpty ? nil : "For \(people)", task.due.map { "Due \($0.shortDay)" }].compactMap(\.self)).joined(separator: " · "))
                }
            } else {
                Text("This isn't available right now.").font(.metaRegular).foregroundStyle(Color.textSecondary)
            }
        }
        .listStyle(.plain)
        .navigationTitle("Processing details")
        .navigationBarTitleDisplayMode(.inline)
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns "Saved" or "Couldn't be fetched" for the Zoom summary. If pending, returns "Fetching"
    ///          when the meeting has happened, else "Not fetched yet".
    private var transcriptText: String {
        switch meeting.transcriptStatus {
        case .ready: "Saved"
        case .error: "Couldn't be fetched"
        case .pending: meeting.hasHappened ? "Fetching" : "Not fetched yet"
        }
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns "Done" or "Failed" for the Ingenious summary. If pending, returns "Not created yet"
    ///          if the Zoom summary is saved, else "Not started".
    private var summaryText: String {
        switch meeting.summaryStatus {
        case .ready: "Done"
        case .error: "Failed"
        case .pending: meeting.transcriptStatus == .ready ? "Not created yet" : "Not started"
        }
    }
}
