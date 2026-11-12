import SwiftUI

/// REQUIRES: AppModel in the environment; signed in with a current organization selected.
/// MODIFIES: roster on pull-to-refresh. Presents PersonSheet for the tapped person and the share sheet for the
///           invite.
/// EFFECTS: Lists the roster in Leader, Executives and Members sections. The Leader and Executives also get
///          an Add people link that shares an invite message. A row opens PersonSheet only if the user may
///          manage that person.
struct PeopleScreen: View {
    @Environment(AppModel.self) private var model
    @State private var managing: Person?
    @State private var failure: String?

    var body: some View {
        List {
            if let failure { FailureLine(detail: failure) }
            // The backend only lets people join an organization themselves, so adding someone means inviting them to join.
            if model.myPosition.canEdit, let orgName = model.currentOrg?.name.capitalized {
                ShareLink(item: inviteText(orgName), subject: Text("Join \(orgName) on Ingenious Meetings")) {
                    ValueRow(title: "Add people", titleColor: .textAccent, note: "Share an invite to join \(orgName).")
                }
            }
            section("Leader", model.roster.filter { $0.position == .leader })
            section("Executives", model.roster.filter { $0.position == .executive })
            section("Members", model.roster.filter { $0.position == .member })
        }
        .listStyle(.plain)
        .refreshable { failure = await model.loadRoster()?.detail }
        .navigationTitle("People")
        .navigationBarTitleDisplayMode(.inline)
        .sheet(item: $managing) { PersonSheet(person: $0) }
    }

    /// REQUIRES: AppModel in the environment.
    /// MODIFIES: managing, set to the person whose row is tapped.
    /// EFFECTS: Shows nothing if entries is empty. Otherwise shows a band titled title and one row per entry,
    ///          with the user's own row marked "(You)". A row shows Manage and is tappable only if
    ///          canManage(entry.position) is true and the row is not the user's own.
    @ViewBuilder
    private func section(_ title: String, _ entries: [RosterEntry]) -> some View {
        if !entries.isEmpty {
            Band(title: title)
            ForEach(entries, id: \.person.id) { entry in
                let isMe = entry.person.id == model.userID
                let manageable = canManage(entry.position) && !isMe
                Button {
                    managing = entry.person
                } label: {
                    HStack {
                        Text(entry.person.fullName + (isMe ? " (You)" : "")).font(.bodyStrong).foregroundStyle(Color.textPrimary)
                        Spacer()
                        if manageable { Text("Manage").font(.bodyStrong).foregroundStyle(Color.textAccent) }
                    }
                }
                .disabled(!manageable)
            }
        }
    }

    /// REQUIRES: orgName is the display name of the current organization.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the invite message for orgName: the server address and the steps to sign in, search
    ///          for the organization and tap Join.
    private func inviteText(_ orgName: String) -> String {
        """
        Join \(orgName) on Ingenious Meetings.

        1. Open Ingenious Meetings and sign in, or create an account. Server: \(model.server)
        2. Tap Join an organization. If you're already in another organization, it's under Organization → Switch organization.
        3. Search for "\(orgName)" and tap Join.
        """
    }

    /// REQUIRES: AppModel in the environment.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns true if the user's position allows managing someone at position target: the Leader
    ///          any target, an Executive only a Member, a Member no one.
    private func canManage(_ target: Position) -> Bool {
        switch model.myPosition {
        case .leader: true
        case .executive: target == .member
        case .member: false
        }
    }
}

/// REQUIRES: AppModel in the environment; person is in the current organization and the user may manage them
///           (the Leader for a Member or Executive, an Executive for a Member).
/// MODIFIES: Server and AppModel through changeRole, transferLeadership and removeMember (roster, tasks,
///           memberships). Presents transfer and remove alerts; dismisses itself after a successful action.
/// EFFECTS: Shows person's role. The Leader can switch it between Member and Executive and save it, with a
///          preview of the tasks the person would be removed from, or transfer leadership to them. Remove is
///          offered unless person is an Executive, who must be set to Member and saved first.
struct PersonSheet: View {
    @Environment(AppModel.self) private var model
    @Environment(\.dismiss) private var dismiss
    let person: Person
    @State private var role = Position.member
    @State private var original = Position.member
    @State private var affected: [RemovedAssignment] = []
    @State private var confirmingTransfer = false
    @State private var confirmingRemove = false
    @State private var failure: String?

    var body: some View {
        let isLeader = model.myPosition == .leader
        EditSheet(title: person.fullName, canSubmit: isLeader && role != original, failure: failure) {
            failure = await model.changeRole(person.id, to: role)?.detail
            return failure == nil
        } content: {
            if isLeader {
                Section("Role") {
                    Picker("Role", selection: $role) {
                        Text(Position.member.rawValue).tag(Position.member)
                        Text(Position.executive.rawValue).tag(Position.executive)
                    }
                    .pickerStyle(.segmented)
                    if role != original {
                        Text(role == .executive
                             ? "\(person.fullName) will see executives-only meetings and tasks and can change who sees what."
                             : "\(person.fullName) will lose access to executives-only meetings and tasks.")
                            .font(.metaRegular).foregroundStyle(Color.textSecondary)
                    }
                }
                if role != original && !affected.isEmpty {
                    Section("Removed from these tasks") {
                        ForEach(affected, id: \.taskID) { Text($0.taskName).font(.bodyStrong) }
                    }
                }
                Section {
                    Button("Transfer leadership", role: .destructive) { confirmingTransfer = true }
                        .font(.bodyStrong)
                        .foregroundStyle(Color.textDanger)
                }
            } else {
                Text(Position.member.rawValue).font(.metaRegular).foregroundStyle(Color.textSecondary)
            }
            Section {
                if original == .executive {
                    ValueRow(title: "Remove from organization", titleColor: .textSecondary, note: "Set the role to Member and save first.")
                } else {
                    Button("Remove from organization", role: .destructive) { confirmingRemove = true }
                        .font(.bodyStrong)
                        .foregroundStyle(Color.textDanger)
                }
            }
        }
        .onAppear {
            original = model.position(of: person.id) ?? .member
            role = original
        }
        .task(id: role) {
            guard isLeader, role != original else { return affected = [] }
            let result = await model.rolePreview(person.id, to: role)
            affected = (try? result.get()) ?? []
            failure = result.failure?.detail
        }
        .alert("Transfer leadership to \(person.fullName)?", isPresented: $confirmingTransfer) {
            Button("Cancel", role: .cancel) {}
            Button("Transfer", role: .destructive) {
                Task {
                    failure = await model.transferLeadership(to: person.id)?.detail
                    if failure == nil { dismiss() }
                }
            }
        } message: {
            Text("\(person.shortName) becomes the leader and you stay an executive. Only the new leader can hand it back.")
        }
        .alert("Remove \(person.fullName)?", isPresented: $confirmingRemove) {
            Button("Cancel", role: .cancel) {}
            Button("Remove", role: .destructive) {
                Task {
                    failure = await model.removeMember(person.id)?.detail
                    if failure == nil { dismiss() }
                }
            }
        } message: {
            Text("\(person.shortName) loses access to \(model.currentOrg?.name.capitalized ?? "the organization") and is removed from its tasks.")
        }
    }
}
