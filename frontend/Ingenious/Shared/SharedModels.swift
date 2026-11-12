import Foundation

/// REQUIRES: Decodes from the JSON string "Member", "Executive" or "Leader"; other strings fail to decode.
/// MODIFIES: Nothing.
/// EFFECTS: A user's role in an organization. Executives and leaders can edit; members cannot.
nonisolated enum Position: String, Decodable {
    case member = "Member", executive = "Executive", leader = "Leader"
    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns true for executive and leader, false for member.
    var canEdit: Bool { self != .member }
}

/// REQUIRES: Decodes from a JSON string: "executives" gives .executives and any other string gives .everyone.
/// MODIFIES: Nothing.
/// EFFECTS: Who can see an item: everyone in the organization or executives only. rawValue is the label.
nonisolated enum Audience: String, CaseIterable, Identifiable, Decodable {
    case everyone = "Everyone", executives = "Executives only"
    var id: Self { self }
    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns "executives" for .executives and "all" for .everyone, the value the API takes.
    var api: String { self == .executives ? "executives" : "all" }

    /// REQUIRES: decoder holds a single JSON string.
    /// MODIFIES: Nothing.
    /// EFFECTS: Sets self to .executives when the string is "executives", otherwise .everyone.
    /// Throws if the value is not a string.
    init(from decoder: any Decoder) throws {
        self = try decoder.singleValueContainer().decode(String.self) == "executives" ? .executives : .everyone
    }
}

/// REQUIRES: Decodes from JSON with user_id; user_name, first_name and last_name may be null or missing.
/// MODIFIES: Nothing.
/// EFFECTS: A user of the app. fullName and shortName give display names, or "Deleted user" if missing.
nonisolated struct Person: Identifiable, Hashable, Decodable {
    let id: Int
    let userName: String?
    let firstName: String?
    let lastName: String?

    enum CodingKeys: String, CodingKey {
        case id = "user_id", userName = "user_name", firstName = "first_name", lastName = "last_name"
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns "First Last" capitalized, or "Deleted user" when the first or last name is nil.
    var fullName: String {
        guard let firstName, let lastName else { return "Deleted user" }
        return "\(firstName) \(lastName)".capitalized
    }
    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the capitalized first name, or "Deleted user" when the first name is nil.
    var shortName: String { firstName?.capitalized ?? "Deleted user" }
}

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: Converts between a Date and the API's "YYYY-MM-DD" calendar-day text, using the current calendar.
nonisolated extension Date {
    /// REQUIRES: Nothing; text should have the form "YYYY-MM-DD".
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns midnight of that day in the current calendar. Returns nil if text is not three
    /// dash-separated integers or the calendar cannot build a date from them.
    // Due dates are calendar days, so they belong to the user's calendar rather than to UTC.
    init?(apiDay text: String) {
        let parts = text.split(separator: "-").compactMap { Int($0) }
        guard parts.count == 3, let date = Calendar.current.date(from: DateComponents(year: parts[0], month: parts[1], day: parts[2])) else { return nil }
        self = date
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns this date's year, month and day in the current calendar as "YYYY-MM-DD".
    var apiDay: String {
        let parts = Calendar.current.dateComponents([.year, .month, .day], from: self)
        return String(format: "%04d-%02d-%02d", parts.year ?? 0, parts.month ?? 0, parts.day ?? 0)
    }
}

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: Adds failure, which exposes the error of a failed Result.
extension Result {
    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the error if this is .failure, or nil if it is .success.
    var failure: Failure? {
        if case let .failure(error) = self { return error }
        return nil
    }
}

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: An error from a server call: detail is the message to show, status is the HTTP status if known.
struct APIError: Error {
    let detail: String
    var status: Int?
    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Creates an error with the given detail and HTTP status (nil by default).
    init(_ detail: String, status: Int? = nil) {
        self.detail = detail
        self.status = status
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns true when status is 403, which Zoom routes use only when Zoom must be reauthorized.
    // Zoom routes answer 403 only when the caller must authorize Zoom again.
    var needsZoomConnection: Bool { status == 403 }
}
