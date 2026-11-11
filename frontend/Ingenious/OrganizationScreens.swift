import SwiftUI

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

    private func inviteText(_ orgName: String) -> String {
        """
        Join \(orgName) on Ingenious Meetings.

        1. Open Ingenious Meetings and sign in, or create an account. Server: \(model.server)
        2. Tap Join an organization. If you're already in another organization, it's under Organization → Switch organization.
        3. Search for "\(orgName)" and tap Join.
        """
    }

    private func canManage(_ target: Position) -> Bool {
        switch model.myPosition {
        case .leader: true
        case .executive: target == .member
        case .member: false
        }
    }
}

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

struct OrganizationsScreen: View {
    @Environment(AppModel.self) private var model
    @State private var creating = false

    var body: some View {
        List {
            ForEach(model.memberships) { membership in
                Button {
                    model.currentOrgID = membership.id
                } label: {
                    HStack {
                        ValueRow(title: membership.name.capitalized, note: membership.position.rawValue)
                        if membership.id == model.currentOrgID { Image(systemName: "checkmark") }
                    }
                }
            }
            Section {
                NavigationLink {
                    JoinScreen()
                } label: {
                    ValueRow(title: "Join an organization", titleColor: .textAccent)
                }
                Button { creating = true } label: {
                    ValueRow(title: "Create an organization", titleColor: .textAccent)
                }
            }
        }
        .listStyle(.plain)
        .refreshable { await model.loadMemberships() }
        .navigationTitle("Organizations")
        .navigationBarTitleDisplayMode(.inline)
        .sheet(isPresented: $creating) { CreateOrganizationSheet() }
    }
}

struct NoOrganizationsScreen: View {
    @Environment(AppModel.self) private var model
    @State private var creating = false

    var body: some View {
        VStack(spacing: 12) {
            Text("You're not in an organization yet.").font(.bodyStrong).foregroundStyle(Color.textPrimary)
            NavigationLink {
                JoinScreen()
            } label: {
                Text("Join an organization").font(.bodyStrong).frame(maxWidth: .infinity, minHeight: 36)
            }
            .buttonStyle(.borderedProminent)
            Button {
                creating = true
            } label: {
                Text("Create an organization").font(.bodyStrong).frame(maxWidth: .infinity, minHeight: 36)
            }
            .buttonStyle(.bordered)
            NavigationLink {
                AccountScreen()
            } label: {
                Text("Account").font(.metaRegular)
            }
            .padding(.top, 8)
        }
        .padding(16)
        .navigationTitle("Organizations")
        .navigationBarTitleDisplayMode(.inline)
        .sheet(isPresented: $creating) { CreateOrganizationSheet() }
    }
}

struct JoinScreen: View {
    @Environment(AppModel.self) private var model
    @State private var query = ""
    @State private var results: OrganizationSearch?
    @State private var failure: String?

    var body: some View {
        List {
            if let failure { FailureLine(detail: failure) }
            TextField("Organization name", text: $query)
                .font(.bodyRegular)
                .textInputAutocapitalization(.never)
                .padding(12)
                .background(Color.surfaceGrouped, in: .rect(cornerRadius: 12))
                .listRowSeparator(.hidden)
            if let results, !results.found && !query.isEmpty {
                Text("No exact match. Names have to match in full, so here are all organizations.")
                    .font(.metaRegular).foregroundStyle(Color.textSecondary)
            }
            ForEach(results?.organizations ?? []) { org in
                Button {
                    Task { failure = await model.join(org.id)?.detail }
                } label: {
                    HStack {
                        Text(org.name.capitalized).font(.bodyStrong).foregroundStyle(Color.textPrimary)
                        Spacer()
                        Text("Join").font(.bodyStrong).foregroundStyle(Color.textAccent)
                    }
                }
            }
        }
        .listStyle(.plain)
        .navigationTitle("Join")
        .navigationBarTitleDisplayMode(.inline)
        .task(id: query) {
            // Each keystroke restarts this task, so only a pause in typing reaches the server.
            try? await Task.sleep(for: .milliseconds(300))
            guard !Task.isCancelled else { return }
            let result = await model.searchOrganizations(query)
            results = try? result.get()
            failure = result.failure?.detail
        }
    }
}

struct CreateOrganizationSheet: View {
    @Environment(AppModel.self) private var model
    @State private var name = ""
    @State private var failure: String?

    var body: some View {
        EditSheet(title: "New organization", action: "Create", canSubmit: !name.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty, failure: failure) {
            failure = await model.registerOrganization(name)?.detail
            return failure == nil
        } content: {
            Section {
                TextField("Organization name", text: $name)
            } header: {
                Text("Name")
            } footer: {
                Text("You'll be its Leader. Names have to be unique.")
            }
        }
    }
}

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
