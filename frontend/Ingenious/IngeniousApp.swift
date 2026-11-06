import SwiftUI

@main
struct IngeniousApp: App {
    @State private var model = AppModel()

    init() {
        // Navigation titles are drawn by UIKit, so they only pick up Figtree through the appearance proxy.
        if let large = UIFont(name: "Figtree-Bold", size: 34), let inline = UIFont(name: "Figtree-SemiBold", size: 17) {
            let bar = UINavigationBar.appearance()
            bar.largeTitleTextAttributes = [.font: UIFontMetrics(forTextStyle: .largeTitle).scaledFont(for: large)]
            bar.titleTextAttributes = [.font: UIFontMetrics(forTextStyle: .headline).scaledFont(for: inline)]
        }
    }

    var body: some Scene {
        WindowGroup {
            RootView()
                .environment(model)
                .tint(.textAccent)
                .preferredColorScheme(.light)
        }
    }
}

struct RootView: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        if !model.isSignedIn {
            WelcomeScreen()
        } else if model.currentOrgID == nil {
            NavigationStack { NoOrganizationsScreen() }
        } else {
            LoadGate(load: model.loadOrganization) { MainTabs() }
                .id(model.currentOrgID)
        }
    }
}

struct MainTabs: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        TabView {
            Tab("Meetings", systemImage: "calendar") { NavigationStack { MeetingsScreen() } }
                .badge(model.myProblemMeetingCount)
            Tab("Tasks", systemImage: "checklist") { NavigationStack { TasksScreen() } }
                .badge(model.unseenAssignmentCount)
            Tab("Ask", systemImage: "bubble.left.and.bubble.right") { NavigationStack { AskScreen() } }
            Tab("Organization", systemImage: "building.2") { NavigationStack { OrganizationScreen() } }
        }
    }
}

// The backend doesn't authenticate callers yet, so signing in names the server and the user_id every request carries.
struct WelcomeScreen: View {
    @Environment(AppModel.self) private var model
    @AppStorage("server") private var server = AppModel.defaultServer
    @AppStorage("userID") private var userID = 1
    @State private var isSigningIn = false
    @State private var failure: String?

    var body: some View {
        NavigationStack {
            Form {
                if let failure { FailureLine(detail: failure) }
                Section("Server") {
                    TextField("Server address", text: $server)
                        .keyboardType(.URL)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                }
                Section {
                    TextField("User ID", value: $userID, format: .number)
                        .keyboardType(.numberPad)
                } header: {
                    Text("User ID")
                } footer: {
                    Text("This version doesn't have passwords yet, so you sign in with your user ID.")
                }
                Button("Sign in") {
                    isSigningIn = true
                    Task {
                        failure = await model.signIn(server: server, userID: userID)?.detail
                        isSigningIn = false
                    }
                }
                .font(.bodyStrong)
                .disabled(isSigningIn || server.isEmpty)
            }
            .navigationTitle("Ingenious Meetings")
        }
    }
}
