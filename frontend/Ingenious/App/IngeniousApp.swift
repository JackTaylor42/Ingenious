import SwiftUI

/// REQUIRES: Nothing.
/// MODIFIES: UINavigationBar appearance (in init); window tap recognizers, through KeyboardDismissal.install.
/// EFFECTS: App entry point. Creates one AppModel and shows RootView in a window with that AppModel in the
///          environment, the textAccent tint and the light color scheme.
@main
struct IngeniousApp: App {
    @State private var model = AppModel()

    /// REQUIRES: Nothing.
    /// MODIFIES: UINavigationBar.appearance() large and inline title text attributes.
    /// EFFECTS: If the Figtree-Bold and Figtree-SemiBold fonts load, sets them, scaled for Dynamic Type,
    ///          as the navigation bar title fonts. Otherwise leaves the default fonts.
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

/// REQUIRES: AppModel in the environment.
/// MODIFIES: AppModel roster, meetings, todoTasks and completedTasks, through loadOrganization in LoadGate.
/// EFFECTS: Shows WelcomeScreen when signed out and NoOrganizationsScreen when signed in with no current
///          organization. Otherwise shows MainTabs once loadOrganization succeeds, reloading on org change.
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

/// REQUIRES: AppModel in the environment; the current organization's data already loaded.
/// MODIFIES: Nothing.
/// EFFECTS: Shows the Meetings, Tasks, Ask and Organization tabs, each in its own NavigationStack. Badges the
///          Meetings tab with myProblemMeetingCount and the Tasks tab with unseenAssignmentCount.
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
