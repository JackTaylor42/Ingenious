import SwiftUI

/// REQUIRES: AppModel in the environment with the current organization's meetings loaded; hosted in a
///           NavigationStack.
/// MODIFIES: meetings, replaced by pull-to-refresh through loadMeetings. Presents RegisterMeetingSheet, which
///           registers a meeting on the server.
/// EFFECTS: Lists the meetings with title, StatusLine, time and an "Executives only" tag; a row opens
///          MeetingDetailScreen. Executives and Leaders also get a "Register a meeting" row.
struct MeetingsScreen: View {
    @Environment(AppModel.self) private var model
    @State private var registering = false
    @State private var failure: String?

    var body: some View {
        List {
            if let failure { FailureLine(detail: failure) }
            // A labeled row, not a toolbar icon, so executives can find registration without hunting for it.
            if model.myPosition.canEdit {
                Button { registering = true } label: {
                    ValueRow(title: "Register a meeting", titleColor: .textAccent, note: "Add a past or upcoming Zoom meeting you host.")
                }
            }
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
        .sheet(isPresented: $registering) { RegisterMeetingSheet() }
    }
}
