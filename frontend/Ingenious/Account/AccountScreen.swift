import SwiftUI

/// REQUIRES: AppModel in the environment; signed in.
/// MODIFIES: The server session (users/logout) and account (users/delete); AppModel session state through
///           signOut and deleteAccount; presents a delete-confirmation alert.
/// EFFECTS: Shows the user's full name (or "User <id>") and username, the Zoom connection section, the Calendar
///          section, a Sign out row, and a Delete account row that asks for confirmation. Shows the error if
///          deletion fails.
struct AccountScreen: View {
    @Environment(AppModel.self) private var model
    @State private var confirmingDelete = false
    @State private var failure: String?

    var body: some View {
        List {
            if let failure { FailureLine(detail: failure) }
            VStack(alignment: .leading, spacing: 4) {
                Text(model.me?.fullName ?? "User \(model.userID ?? 0)").font(.titleSmall).foregroundStyle(Color.textPrimary)
                if let userName = model.me?.userName {
                    Text("@\(userName)").font(.caption).foregroundStyle(Color.textSecondary)
                }
            }
            ZoomConnectionSection()
            CalendarSection()
            Band(title: "Account")
            Button { Task { await model.signOut() } } label: {
                ValueRow(title: "Sign out", titleColor: .textAccent)
            }
            Button { confirmingDelete = true } label: {
                ValueRow(title: "Delete account", titleColor: .textDanger)
            }
        }
        .listStyle(.plain)
        .navigationTitle("Account")
        .navigationBarTitleDisplayMode(.inline)
        .alert("Delete your account?", isPresented: $confirmingDelete) {
            Button("Cancel", role: .cancel) {}
            Button("Delete", role: .destructive) { Task { failure = await model.deleteAccount()?.detail } }
        } message: {
            Text("You will leave every organization and your chat history will be deleted.")
        }
    }
}
