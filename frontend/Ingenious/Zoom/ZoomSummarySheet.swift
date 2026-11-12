import SwiftUI

/// REQUIRES: AppModel in the environment, signed in with a current organization as an executive or leader;
/// meeting is a registered meeting.
/// MODIFIES: Its own @State. Server data (Zoom summary, Ingenious summary, tasks), model.meetings and the
/// task lists (fetchZoomSummary, createSummary); model.zoomConnected through the Zoom calls.
/// EFFECTS: Shows the meeting's Zoom sessions. Get saves the chosen session's Zoom summary, then creates
/// the Ingenious summary and tasks, showing progress. Failures show in the form, with Connect Zoom on a 403.
struct ZoomSummarySheet: View {
    @Environment(AppModel.self) private var model
    let meeting: Meeting
    @State private var sessions: [ZoomSession]?
    @State private var selected: String?
    @State private var progress: String?
    @State private var needsZoom = false
    @State private var failure: String?

    var body: some View {
        EditSheet(title: "Zoom summary", action: "Get", canSubmit: selected != nil, failure: failure) {
            guard let selected else { return false }
            progress = "Fetching Zoom's summary…"
            defer { progress = nil }
            if let error = await model.fetchZoomSummary(meeting.id, session: selected) {
                failure = error.detail
                needsZoom = error.needsZoomConnection
                return false
            }
            progress = "Creating the summary and tasks. This can take up to two minutes."
            failure = await model.createSummary(meeting.id).map { "Zoom's summary was saved, but the Ingenious summary failed: \($0.detail)" }
            return failure == nil
        } content: {
            if let progress {
                Section {
                    HStack(spacing: 10) {
                        ProgressView()
                        Text(progress).font(.metaRegular).foregroundStyle(Color.textSecondary)
                    }
                }
            }
            if needsZoom {
                Section {
                    ConnectZoomButton { Task { await loadSessions() } }
                } footer: {
                    Text("Connect the Zoom account that hosted this meeting.")
                }
            }
            Section {
                if let sessions {
                    if sessions.isEmpty {
                        Text("No ended sessions since the start of last month.").foregroundStyle(Color.textSecondary)
                    }
                    ForEach(sessions) { session in
                        Button {
                            selected = session.id
                        } label: {
                            HStack {
                                ValueRow(title: session.start.dayAndTime, note: "Ended \(session.end.formatted(date: .omitted, time: .shortened))")
                                if selected == session.id { Image(systemName: "checkmark") }
                            }
                        }
                    }
                } else if failure == nil {
                    ProgressView()
                }
            } header: {
                Text(meeting.title)
            } footer: {
                Text("Choose the session that was this meeting. Ingenious saves Zoom's summary, then creates topics, decisions and tasks from it.")
            }
        }
        .task { await loadSessions() }
    }

    /// REQUIRES: Signed in; meeting is a registered meeting.
    /// MODIFIES: sessions, selected, failure and needsZoom. model.zoomConnected through model.zoomSessions.
    /// EFFECTS: Loads the meeting's Zoom sessions into sessions, which is nil on error. Selects the session
    /// if there is exactly one, otherwise keeps the selection. Sets failure, and needsZoom on a 403.
    private func loadSessions() async {
        let result = await model.zoomSessions(meeting.id)
        sessions = try? result.get()
        selected = sessions?.count == 1 ? sessions?.first?.id : selected
        failure = result.failure?.detail
        needsZoom = result.failure?.needsZoomConnection ?? false
    }
}
