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
        if model.me == nil {
            WelcomeScreen()
        } else if model.currentOrg == nil {
            NavigationStack { NoOrganizationsScreen() }
        } else {
            MainTabs().id(model.currentOrgID)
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

// Sign-in is out of scope, so a demo user stands in for it and supplies the API's user_id.
struct WelcomeScreen: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        NavigationStack {
            List {
                Section {
                    Text("Choose who to use the app as.").font(.metaRegular).foregroundStyle(Color.textSecondary)
                }
                Section {
                    ForEach(model.people) { person in
                        Button {
                            model.signIn(person.id)
                        } label: {
                            ValueRow(title: person.fullName, value: description(for: person))
                        }
                    }
                }
            }
            .listStyle(.plain)
            .navigationTitle("Ingenious Meetings")
        }
    }

    private func description(for person: Person) -> String {
        let demo = model.organizations.first { $0.id == 1 }
        return demo.flatMap { model.position(of: person.id, in: $0)?.rawValue } ?? "No organization"
    }
}
