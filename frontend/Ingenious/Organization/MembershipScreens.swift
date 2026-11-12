import SwiftUI

/// REQUIRES: AppModel in the environment; signed in.
/// MODIFIES: currentOrgID when a membership row is tapped; memberships on pull-to-refresh. Presents
///           CreateOrganizationSheet.
/// EFFECTS: Lists the user's memberships with their position, checkmarking the current organization; tapping
///          a row makes it current. Offers Join an organization (JoinScreen) and Create an organization.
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

/// REQUIRES: AppModel in the environment; signed in with no current organization; inside a NavigationStack.
/// MODIFIES: Presents CreateOrganizationSheet.
/// EFFECTS: Shows a notice that the user is not in an organization, with links to JoinScreen and AccountScreen
///          and a button to create an organization.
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

/// REQUIRES: AppModel in the environment; signed in.
/// MODIFIES: Server and AppModel through join: adds the user to the tapped organization as a Member and
///           sets memberships and currentOrgID.
/// EFFECTS: Searches organizations by name when shown and after typing pauses for 300 ms. Lists the results,
///          each with a Join button, and notes when a non-empty query matches no name exactly.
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

/// REQUIRES: AppModel in the environment; signed in.
/// MODIFIES: Server and AppModel through registerOrganization: creates the organization with the user as its
///           Leader and sets memberships and currentOrgID. Dismisses itself after success.
/// EFFECTS: Shows a name field. Create is enabled once the name is not blank after trimming whitespace. Shows
///          the failure message if the name is rejected, such as a name already in use.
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
