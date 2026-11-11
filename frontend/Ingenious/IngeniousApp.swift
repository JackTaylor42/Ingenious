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
                .onAppear { KeyboardDismissal.shared.install() }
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

struct WelcomeScreen: View {
    @Environment(AppModel.self) private var model
    @AppStorage("server") private var server = AppModel.defaultServer
    // Fields stay in memory and clear when switching forms, so one form never pre-fills the other.
    @State private var userName = ""
    @State private var password = ""
    @State private var creating = false
    @State private var firstName = ""
    @State private var lastName = ""
    @State private var isSigningIn = false
    @State private var failure: String?

    var body: some View {
        NavigationStack {
            Form {
                if let notice = failure ?? model.sessionNotice {
                    Section { FailureLine(detail: notice) }
                }
                Section {
                    Picker("Account", selection: $creating) {
                        Text("Sign in").tag(false)
                        Text("Create account").tag(true)
                    }
                    .pickerStyle(.segmented)
                    .listRowBackground(Color.clear)
                    .listRowInsets(EdgeInsets())
                }
                Section {
                    if creating {
                        TextField("First name", text: $firstName)
                        TextField("Last name", text: $lastName)
                    }
                    TextField("Username", text: $userName)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                    SecureField("Password", text: $password)
                } header: {
                    Text("Account")
                } footer: {
                    if creating { Text("Passwords are 8 to 20 characters with no spaces.") }
                }
                Section {
                    Button(creating ? "Create account" : "Sign in") {
                        isSigningIn = true
                        Task {
                            let error = creating
                                ? await model.createAccount(server: server, userName: userName, firstName: firstName, lastName: lastName, password: password)
                                : await model.signIn(server: server, userName: userName, password: password)
                            failure = error?.detail
                            if error == nil { password = "" }
                            isSigningIn = false
                        }
                    }
                    .font(.bodyStrong)
                    .disabled(isSigningIn || server.isEmpty || userName.isEmpty || password.isEmpty)
                }
                Section("Server") {
                    TextField("Server address", text: $server)
                        .keyboardType(.URL)
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                }
            }
            .navigationTitle("Ingenious Meetings")
            .onChange(of: creating) {
                userName = ""
                password = ""
                firstName = ""
                lastName = ""
                failure = nil
                model.sessionNotice = nil
            }
        }
    }
}
