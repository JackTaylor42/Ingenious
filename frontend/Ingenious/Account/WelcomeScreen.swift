import SwiftUI

/// REQUIRES: AppModel in the environment.
/// MODIFIES: The "server" value in UserDefaults; AppModel session state and sessionNotice through signIn and
///           createAccount; a new account on the server when creating one.
/// EFFECTS: Shows a Sign in / Create account picker, name fields when creating, username, password and
///          server address fields, and a submit button. Submitting calls createAccount or signIn and shows
///          the error. Switching forms clears the fields and messages. Shows sessionNotice if no error.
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
