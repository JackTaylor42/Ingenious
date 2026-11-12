import SwiftUI

/// REQUIRES: AppModel in the environment, signed in with a current organization; shown to an executive or
/// leader.
/// MODIFIES: Its own @State. Server data and model.meetings through model.registerMeeting;
/// model.zoomConnected through the Zoom calls.
/// EFFECTS: Shows a sheet to find a Zoom meeting by number, pick one, set its title and audience, and
/// register it. Shows any failure in the form, with a Connect Zoom button when Zoom must be reauthorized.
struct RegisterMeetingSheet: View {
    @Environment(AppModel.self) private var model
    @State private var number = ""
    @State private var candidates: [ZoomMeeting]?
    @State private var selected: ZoomMeeting?
    @State private var title = ""
    @State private var audience = Audience.everyone
    @State private var isSearching = false
    @State private var needsZoom = false
    @State private var failure: String?

    var body: some View {
        EditSheet(title: "Register a meeting", action: "Register", canSubmit: selected != nil && !title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty, failure: failure) {
            guard let selected else { return false }
            let error = await model.registerMeeting(selected, title: title, audience: audience)
            failure = error?.detail
            needsZoom = error?.needsZoomConnection ?? false
            return error == nil
        } content: {
            Section {
                TextField("Meeting number", text: $number)
                    .keyboardType(.numberPad)
                Button(isSearching ? "Finding…" : "Find meeting") { Task { await find() } }
                    .disabled(zoomNumber == nil || isSearching)
            } header: {
                Text("Zoom meeting")
            } footer: {
                Text("The number from the Zoom invite. Finds meetings you host, past or upcoming, from the start of last month.")
            }
            if needsZoom {
                Section {
                    ConnectZoomButton { Task { await find() } }
                } footer: {
                    Text("Connect the Zoom account that hosts this meeting.")
                }
            }
            if let candidates {
                Section("Choose the meeting") {
                    if candidates.isEmpty {
                        Text("No meetings match.").foregroundStyle(Color.textSecondary)
                    }
                    ForEach(candidates) { meeting in
                        Button {
                            selected = meeting
                            title = meeting.title
                        } label: {
                            HStack {
                                ValueRow(title: meeting.title, value: meeting.start < .now ? "Past" : nil, note: meeting.start.dayAndTime)
                                if selected?.id == meeting.id { Image(systemName: "checkmark") }
                            }
                        }
                    }
                }
            }
            if selected != nil {
                Section("Name in Ingenious") {
                    TextField("Title", text: $title)
                }
                Picker("Who can see this", selection: $audience) {
                    ForEach(Audience.allCases) { Text($0.rawValue).tag($0) }
                }
                .pickerStyle(.segmented)
            }
        }
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the digits of number as a positive Int, or nil if there are none or the value is 0.
    // Invites show the number with spaces or dashes; the API takes the bare digits.
    private var zoomNumber: Int? {
        Int(number.filter(\.isNumber)).flatMap { $0 > 0 ? $0 : nil }
    }

    /// REQUIRES: Signed in. Does nothing when zoomNumber is nil.
    /// MODIFIES: isSearching, candidates, selected, title, failure and needsZoom. model.zoomConnected through
    /// model.findZoomMeetings.
    /// EFFECTS: Looks up the meetings for zoomNumber and stores them in candidates, which is nil on error.
    /// Selects the match and copies its title if there is exactly one. Sets failure, and needsZoom on a 403.
    private func find() async {
        guard let zoomNumber else { return }
        isSearching = true
        defer { isSearching = false }
        let result = await model.findZoomMeetings(zoomNumber)
        candidates = try? result.get()
        selected = candidates?.count == 1 ? candidates?.first : nil
        title = selected?.title ?? ""
        failure = result.failure?.detail
        needsZoom = result.failure?.needsZoomConnection ?? false
    }
}
