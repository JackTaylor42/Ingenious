import AuthenticationServices
import SwiftUI

/// REQUIRES: AppModel in the environment and a signed-in user. onConnected defaults to doing nothing.
/// MODIFIES: Its own @State (isConnecting, failure). The user's Zoom connection on the server and
/// model.zoomConnected, through model.connectZoom.
/// EFFECTS: Shows a Connect Zoom button, titled Reconnect Zoom when already connected. It runs Zoom's web
/// sign-in, sends the returned code to the server, shows any failure below and calls onConnected on success.
// Zoom sign-in runs in a web session; the server forwards Zoom's result to ingenious:// and keeps the token exchange to itself.
struct ConnectZoomButton: View {
    @Environment(AppModel.self) private var model
    @Environment(\.webAuthenticationSession) private var webAuthenticationSession
    var onConnected: () -> Void = {}
    @State private var isConnecting = false
    @State private var failure: String?

    var body: some View {
        Button(isConnecting ? "Connecting…" : model.zoomConnected ? "Reconnect Zoom" : "Connect Zoom") {
            Task { await connect() }
        }
        .font(.bodyStrong)
        .foregroundStyle(isConnecting ? Color.textSecondary : Color.textAccent)
        .disabled(isConnecting)
        if let failure { FailureLine(detail: failure) }
    }

    /// REQUIRES: Signed in; the server URL in model is valid.
    /// MODIFIES: isConnecting and failure. The Zoom connection on the server and model.zoomConnected,
    /// through model.connectZoom.
    /// EFFECTS: Opens Zoom's web sign-in with a fresh state and sends the returned code to model.connectZoom.
    /// Sets failure on a state mismatch, missing code or connectZoom error; a cancelled sign-in sets none.
    private func connect() async {
        let state = UUID().uuidString
        guard let url = model.zoomAuthorizationURL(state: state) else { return }
        isConnecting = true
        defer { isConnecting = false }
        // Cancelling the sign-in sheet throws; that's not a failure worth reporting.
        guard let callback = try? await webAuthenticationSession.authenticate(using: url, callback: .customScheme("ingenious"), preferredBrowserSession: .ephemeral, additionalHeaderFields: [:]) else { return }
        let items = URLComponents(url: callback, resolvingAgainstBaseURL: false)?.queryItems ?? []
        let value = { (name: String) in items.first { $0.name == name }?.value }
        // A state that doesn't match means the result belongs to some other attempt.
        guard value("state") == state else { return failure = "Zoom sign-in didn't match this attempt. Try again." }
        guard let code = value("code") else { return failure = "Zoom access wasn't granted." }
        failure = await model.connectZoom(code: code)?.detail
        if failure == nil { onConnected() }
    }
}

/// REQUIRES: AppModel in the environment; used inside a List, since it adds list row modifiers.
/// MODIFIES: Nothing directly; its ConnectZoomButton changes the Zoom connection and model.zoomConnected.
/// EFFECTS: Shows a Zoom band, then "Already connected to Zoom." when model.zoomConnected is true and an
/// explanation otherwise, followed by a ConnectZoomButton.
struct ZoomConnectionSection: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        Band(title: "Zoom")
        if model.zoomConnected {
            HStack(spacing: 8) {
                Image(systemName: "checkmark.circle.fill").foregroundStyle(Color.textAccent)
                Text("Already connected to Zoom.").foregroundStyle(Color.textPrimary)
            }
            .font(.metaMedium)
            .listRowSeparator(.hidden)
        } else {
            Text("Connect the Zoom account that hosts your meetings so executives can register them and fetch their summaries.")
                .font(.metaRegular).foregroundStyle(Color.textSecondary)
                .listRowSeparator(.hidden)
        }
        ConnectZoomButton()
    }
}
