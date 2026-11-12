import Foundation

/// REQUIRES: A JSON object holding the Person fields (user_id, user_name, first_name, last_name) and a
///           "position" of Member, Executive or Leader.
/// MODIFIES: Nothing.
/// EFFECTS: One row of an organization roster: a Person paired with their Position in that organization.
// Roster entries are a person's fields plus their position, flattened into one object.
nonisolated struct RosterEntry: Decodable {
    let person: Person
    let position: Position

    private enum CodingKeys: CodingKey { case position }

    /// REQUIRES: decoder holds one JSON object that decodes as a Person and has a valid "position" value.
    /// MODIFIES: Nothing.
    /// EFFECTS: Decodes person from the whole object and position from its "position" key.
    ///          Throws if either fails.
    init(from decoder: any Decoder) throws {
        person = try Person(from: decoder)
        position = try decoder.container(keyedBy: CodingKeys.self).decode(Position.self, forKey: .position)
    }
}

/// REQUIRES: A JSON object with org_id (Int), org_name (String) and position (Member, Executive or Leader).
/// MODIFIES: Nothing.
/// EFFECTS: The signed-in user's membership in one organization: its id and name, and the user's
///          Position in it.
nonisolated struct Membership: Identifiable, Decodable {
    let id: Int
    let name: String
    let position: Position

    enum CodingKeys: String, CodingKey { case id = "org_id", name = "org_name", position }
}

/// REQUIRES: A JSON object with org_id (Int) and org_name (String).
/// MODIFIES: Nothing.
/// EFFECTS: An organization's id and name, as returned by organization search and registration.
nonisolated struct OrganizationName: Identifiable, Decodable {
    let id: Int
    let name: String

    enum CodingKeys: String, CodingKey { case id = "org_id", name = "org_name" }
}

/// REQUIRES: A JSON object with found (Bool) and organizations (an array of org_id and org_name objects).
/// MODIFIES: Nothing.
/// EFFECTS: The reply of organizations/search. found is true for an exact name match, which is the only
///          organization listed; otherwise it is false and every organization is listed.
nonisolated struct OrganizationSearch: Decodable {
    let found: Bool
    let organizations: [OrganizationName]
}

/// REQUIRES: A JSON object with task_id (Int) and task_name (String).
/// MODIFIES: Nothing.
/// EFFECTS: A task that a member would be removed from by a role change, as listed by the role preview.
nonisolated struct RemovedAssignment: Decodable {
    let taskID: Int
    let taskName: String

    enum CodingKeys: String, CodingKey { case taskID = "task_id", taskName = "task_name" }
}
