import SwiftUI

/// REQUIRES: AppModel in the environment; signed in with a current organization selected.
/// MODIFIES: roster on pull-to-refresh. On confirmation, the server (the user leaves, or the Leader permanently
///           deletes, the current organization), memberships and currentOrgID. Presents leave and delete alerts.
/// EFFECTS: Shows the signed-in user's name and position, with links to People (with its count), Switch
///          organization and Account. A Leader gets Delete and a Leave row that is not tappable, with a note to
///          transfer leadership first; other users get Leave. Shows the last failure message at the top.
struct OrganizationScreen: View {
    @Environment(AppModel.self) private var model
    @State private var confirmingLeave = false
    @State private var confirmingDelete = false
    @State private var failure: String?

    var body: some View {
        let isLeader = model.myPosition == .leader
        let orgName = model.currentOrg?.name.capitalized ?? ""
        List {
            if let failure { FailureLine(detail: failure) }
            Text("Signed in as \(model.me?.fullName ?? "User \(model.userID ?? 0)") · \(model.myPosition.rawValue)")
                .font(.metaRegular).foregroundStyle(Color.textSecondary)
                .listRowSeparator(.hidden)
            NavigationLink {
                PeopleScreen()
            } label: {
                ValueRow(title: "People", value: "\(model.roster.count)")
            }
            NavigationLink {
                OrganizationsScreen()
            } label: {
                ValueRow(title: "Switch organization")
            }
            NavigationLink {
                AccountScreen()
            } label: {
                ValueRow(title: "Account")
            }
            if isLeader {
                ValueRow(title: "Leave \(orgName)", titleColor: .textSecondary, note: "Transfer leadership first, in People.")
                Button { confirmingDelete = true } label: {
                    ValueRow(title: "Delete \(orgName)", titleColor: .textDanger)
                }
            } else {
                Button { confirmingLeave = true } label: {
                    ValueRow(title: "Leave \(orgName)", titleColor: .textDanger)
                }
            }
        }
        .listStyle(.plain)
        .refreshable { failure = await model.loadRoster()?.detail }
        .navigationTitle(orgName)
        .alert("Leave \(orgName)?", isPresented: $confirmingLeave) {
            Button("Cancel", role: .cancel) {}
            Button("Leave", role: .destructive) { Task { failure = await model.leaveCurrentOrg()?.detail } }
        } message: {
            Text("You'll be removed from its tasks and lose access to it.")
        }
        .alert("Delete \(orgName)?", isPresented: $confirmingDelete) {
            Button("Cancel", role: .cancel) {}
            Button("Delete", role: .destructive) { Task { failure = await model.deleteCurrentOrg()?.detail } }
        } message: {
            Text("This permanently deletes its meetings, tasks and history for everyone. It can't be restored.")
        }
    }
}
