import AuthenticationServices
import SwiftUI

// Zoom sign-in runs in a web session; the server forwards Zoom's result to ingenious:// and keeps the token exchange to itself.
struct ConnectZoomButton: View {
    @Environment(AppModel.self) private var model
    @Environment(\.webAuthenticationSession) private var webAuthenticationSession
    var onConnected: () -> Void = {}
    @State private var isConnecting = false
    @State private var connected = false
    @State private var failure: String?

    var body: some View {
        Button(connected ? "Zoom connected" : isConnecting ? "Connecting…" : "Connect Zoom") {
            Task { await connect() }
        }
        .font(.bodyStrong)
        .foregroundStyle(isConnecting || connected ? Color.textSecondary : Color.textAccent)
        .disabled(isConnecting || connected)
        if let failure { FailureLine(detail: failure) }
    }

    private func connect() async {
        let state = UUID().uuidString
        guard let url = model.zoomAuthorizationURL(state: state) else { return }
        isConnecting = true
        defer { isConnecting = false }
        // Cancelling the sign-in sheet throws; that's not a failure worth reporting.
        guard let callback = try? await webAuthenticationSession.authenticate(using: url, callback: .customScheme("ingenious"), preferredBrowserSession: .shared, additionalHeaderFields: [:]) else { return }
        let items = URLComponents(url: callback, resolvingAgainstBaseURL: false)?.queryItems ?? []
        let value = { (name: String) in items.first { $0.name == name }?.value }
        // A state that doesn't match means the result belongs to some other attempt.
        guard value("state") == state else { return failure = "Zoom sign-in didn't match this attempt. Try again." }
        guard let code = value("code") else { return failure = "Zoom access wasn't granted." }
        failure = await model.connectZoom(code: code)?.detail
        connected = failure == nil
        if connected { onConnected() }
    }
}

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
                Text("The number from the Zoom invite. Only upcoming meetings you host are found.")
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
                        Text("No upcoming meetings match.").foregroundStyle(Color.textSecondary)
                    }
                    ForEach(candidates) { meeting in
                        Button {
                            selected = meeting
                            title = meeting.title
                        } label: {
                            HStack {
                                ValueRow(title: meeting.title, note: meeting.start.dayAndTime)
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

    // Invites show the number with spaces or dashes; the API takes the bare digits.
    private var zoomNumber: Int? {
        Int(number.filter(\.isNumber)).flatMap { $0 > 0 ? $0 : nil }
    }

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
                        Text("No ended sessions in the past month.").foregroundStyle(Color.textSecondary)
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

    private func loadSessions() async {
        let result = await model.zoomSessions(meeting.id)
        sessions = try? result.get()
        selected = sessions?.count == 1 ? sessions?.first?.id : selected
        failure = result.failure?.detail
        needsZoom = result.failure?.needsZoomConnection ?? false
    }
}
