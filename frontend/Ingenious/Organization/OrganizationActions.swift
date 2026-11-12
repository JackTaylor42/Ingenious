import Foundation

/// REQUIRES: A JSON object with "organizations", an array of Membership objects.
/// MODIFIES: Nothing.
/// EFFECTS: The reply body of organizations/list: the organizations the user belongs to.
private nonisolated struct OrganizationList: Decodable { let organizations: [Membership] }
/// REQUIRES: A JSON object with "people", an array of RosterEntry objects.
/// MODIFIES: Nothing.
/// EFFECTS: The reply body of organizations/read: the organization's roster.
private nonisolated struct OrganizationDetail: Decodable { let people: [RosterEntry] }
/// REQUIRES: A JSON object with "removed_assignment", an array of RemovedAssignment objects.
/// MODIFIES: Nothing.
/// EFFECTS: The reply body of organizations/member-role-preview: tasks the member would be removed from.
private nonisolated struct RolePreview: Decodable {
    let removedAssignment: [RemovedAssignment]
    enum CodingKeys: String, CodingKey { case removedAssignment = "removed_assignment" }
}

/// REQUIRES: Nothing; each member lists its own preconditions.
/// MODIFIES: memberships, roster and currentOrgID through its actions. A 401 reply from the server ends the
///           session (endSession).
/// EFFECTS: Adds organization lookups (currentOrg, myPosition, me, position(of:), names, shortNames) and the
///          organizations/* actions. Each change action reloads the memberships, roster or tasks it affects.
extension AppModel {
    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the membership whose id equals currentOrgID, or nil if there is none.
    var currentOrg: Membership? { memberships.first { $0.id == currentOrgID } }
    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the user's position in currentOrg, or Member if there is no current organization.
    var myPosition: Position { currentOrg?.position ?? .member }
    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the Person in roster whose id equals userID, or nil if the roster has no such person.
    var me: Person? { roster.first { $0.person.id == userID }?.person }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the position of the roster entry whose person id equals userID, or nil if none matches.
    func position(of userID: Int) -> Position? {
        roster.first { $0.person.id == userID }?.position
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the full names of people, sorted alphabetically and joined with ", ".
    ///          Empty input gives "".
    func names(_ people: [Person]) -> String {
        people.map(\.fullName).sorted().joined(separator: ", ")
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the first names of people, sorted and joined with ", ". With more than two, returns the
    ///          first two followed by " +N", where N is the number left out.
    func shortNames(_ people: [Person]) -> String {
        let all = people.map(\.shortName).sorted()
        return all.count > 2 ? all.prefix(2).joined(separator: ", ") + " +\(all.count - 2)" : all.joined(separator: ", ")
    }


    /// REQUIRES: Signed in (userID and the login ticket are set).
    /// MODIFIES: memberships; left unchanged on failure.
    /// EFFECTS: Reads organizations/list and replaces memberships with the reply. Returns nil on success,
    ///          else the APIError.
    @discardableResult
    func loadMemberships() async -> APIError? {
        let result: Result<OrganizationList, APIError> = await read("organizations/list")
        return result.map { memberships = $0.organizations }.failure
    }

    /// REQUIRES: Signed in; currentOrgID is an organization the user belongs to.
    /// MODIFIES: roster, meetings, todoTasks and completedTasks; each is left unchanged if its own load fails.
    /// EFFECTS: Loads the roster, meetings and tasks concurrently. Returns nil if all three succeed, else the
    ///          first failure in that order.
    func loadOrganization() async -> APIError? {
        async let roster = loadRoster()
        async let meetings = loadMeetings()
        async let tasks = loadTasks()
        return await [roster, meetings, tasks].compactMap(\.self).first
    }

    /// REQUIRES: Signed in; currentOrgID is an organization the user belongs to.
    /// MODIFIES: roster; left unchanged on failure.
    /// EFFECTS: Reads organizations/read for currentOrgID and replaces roster with the people in the reply.
    ///          Returns nil on success, else the APIError.
    @discardableResult
    func loadRoster() async -> APIError? {
        let result: Result<OrganizationDetail, APIError> = await read("organizations/read", inOrg([:]))
        return result.map { roster = $0.people }.failure
    }

    // MARK: Organization

    /// REQUIRES: Signed in as the Leader; currentOrgID is set; memberID is another current member; position is
    ///           .member or .executive.
    /// MODIFIES: Nothing.
    /// EFFECTS: Reads organizations/member-role-preview. Returns the tasks memberID would be removed from if
    ///          given position (empty for a promotion), or the APIError on failure.
    func rolePreview(_ memberID: Int, to position: Position) async -> Result<[RemovedAssignment], APIError> {
        let result: Result<RolePreview, APIError> = await read("organizations/member-role-preview", inOrg(["member_user_id": memberID, "position": position.rawValue]))
        return result.map(\.removedAssignment)
    }

    /// REQUIRES: Signed in as the Leader; currentOrgID is set; memberID is another current member whose role
    ///           differs from position (.member or .executive).
    /// MODIFIES: Server: memberID's role, and on demotion their executives-only task assignments. roster,
    ///           todoTasks and completedTasks.
    /// EFFECTS: Calls organizations/member-role, then reloads the roster and tasks. Returns nil on success,
    ///          else the first APIError (from the change, then the roster reload, then the task reload).
    func changeRole(_ memberID: Int, to position: Position) async -> APIError? {
        if let error = await change("organizations/member-role", inOrg(["member_user_id": memberID, "position": position.rawValue])) { return error }
        async let roster = loadRoster()
        async let tasks = loadTasks()
        return await [roster, tasks].compactMap(\.self).first
    }

    /// REQUIRES: Signed in as the current Leader; currentOrgID is set; userID is another current member.
    /// MODIFIES: Server: userID becomes Leader and the former Leader becomes Executive. memberships, roster.
    /// EFFECTS: Calls organizations/transfer-leadership, then reloads memberships and the roster.
    ///          Returns nil on success, else the first APIError.
    func transferLeadership(to userID: Int) async -> APIError? {
        if let error = await change("organizations/transfer-leadership", inOrg(["new_leader_user_id": userID])) { return error }
        async let memberships = loadMemberships()
        async let roster = loadRoster()
        return await [memberships, roster].compactMap(\.self).first
    }

    /// REQUIRES: Signed in as the Leader or an Executive; currentOrgID is set; userID is a current
    ///           Member (not an Executive or the Leader).
    /// MODIFIES: Server: userID's membership and task assignments in the organization. roster, todoTasks and
    ///           completedTasks.
    /// EFFECTS: Calls organizations/remove-member, then reloads the roster and tasks. Returns nil on success,
    ///          else the first APIError.
    func removeMember(_ userID: Int) async -> APIError? {
        if let error = await change("organizations/remove-member", inOrg(["member_user_id": userID])) { return error }
        async let roster = loadRoster()
        async let tasks = loadTasks()
        return await [roster, tasks].compactMap(\.self).first
    }

    /// REQUIRES: Signed in; currentOrgID is set; the user is a Member or Executive (a Leader must
    ///           transfer leadership first).
    /// MODIFIES: Server: the user's membership and task assignments in that organization.
    ///           memberships, currentOrgID.
    /// EFFECTS: Calls organizations/leave, then reloads memberships and selects the first one, or none
    ///          if empty. Returns nil on success, else the first APIError.
    func leaveCurrentOrg() async -> APIError? {
        if let error = await change("organizations/leave", inOrg([:])) { return error }
        return await reloadMemberships(selecting: nil)
    }

    /// REQUIRES: Signed in as the Leader; currentOrgID is an existing organization.
    /// MODIFIES: Server: permanently deletes the organization with its memberships, meetings, tasks and task
    ///           histories. memberships, currentOrgID.
    /// EFFECTS: Calls organizations/delete, then reloads memberships and selects the first one, or none
    ///          if empty. Returns nil on success, else the first APIError.
    func deleteCurrentOrg() async -> APIError? {
        if let error = await change("organizations/delete", inOrg([:])) { return error }
        return await reloadMemberships(selecting: nil)
    }

    /// REQUIRES: Signed in.
    /// MODIFIES: memberships and currentOrgID. currentOrgID is set even if the reload fails.
    /// EFFECTS: Reloads memberships, then sets currentOrgID to orgID, or to the first membership's id if
    ///          orgID is nil (nil if there is none). Returns the APIError from the reload, or nil on success.
    private func reloadMemberships(selecting orgID: Int?) async -> APIError? {
        let error = await loadMemberships()
        currentOrgID = orgID ?? memberships.first?.id
        return error
    }

    /// REQUIRES: Signed in.
    /// MODIFIES: Nothing.
    /// EFFECTS: Reads organizations/search for query. Returns the OrganizationSearch (the exact name match, or
    ///          every organization if none matches), or the APIError on failure.
    func searchOrganizations(_ query: String) async -> Result<OrganizationSearch, APIError> {
        await read("organizations/search", ["query": query])
    }

    /// REQUIRES: Signed in; orgID is an existing organization the user has not joined.
    /// MODIFIES: Server: adds the user to orgID as a Member. memberships, currentOrgID.
    /// EFFECTS: Calls organizations/add-member, then reloads memberships and selects orgID. Returns nil on
    ///          success, else the first APIError.
    func join(_ orgID: Int) async -> APIError? {
        if let error = await change("organizations/add-member", ["org_id": orgID]) { return error }
        return await reloadMemberships(selecting: orgID)
    }

    /// REQUIRES: Signed in; name is not blank and is not the name of an existing organization.
    /// MODIFIES: Server: creates the organization with the user as its Leader. memberships, currentOrgID.
    /// EFFECTS: Calls organizations/register, then reloads memberships and selects the new organization.
    ///          Returns nil on success, else the first APIError.
    func registerOrganization(_ name: String) async -> APIError? {
        let result: Result<OrganizationName, APIError> = await read("organizations/register", ["org_name": name])
        switch result {
        case let .success(org): return await reloadMemberships(selecting: org.id)
        case let .failure(error): return error
        }
    }
}
