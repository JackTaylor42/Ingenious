import Foundation

/// REQUIRES: Decodes from JSON with title, start_time (a date), zoom_number and optionally occurrence_id.
/// MODIFIES: Nothing.
/// EFFECTS: A Zoom meeting, or one occurrence of it when occurrenceID is set, that can be registered.
nonisolated struct ZoomMeeting: Identifiable, Decodable {
    let title: String
    let start: Date
    let zoomNumber: Int
    let occurrenceID: String?
    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns "<zoomNumber>-<occurrenceID>", with an empty second part when occurrenceID is nil.
    var id: String { "\(zoomNumber)-\(occurrenceID ?? "")" }

    enum CodingKeys: String, CodingKey {
        case title, start = "start_time", zoomNumber = "zoom_number", occurrenceID = "occurrence_id"
    }
}

/// REQUIRES: Decodes from JSON with uuid (a string), start_time and end_time (dates).
/// MODIFIES: Nothing.
/// EFFECTS: One Zoom session of a meeting, identified by Zoom's uuid, with its start and end times.
nonisolated struct ZoomSession: Identifiable, Decodable {
    let id: String
    let start: Date
    let end: Date

    enum CodingKeys: String, CodingKey { case id = "uuid", start = "start_time", end = "end_time" }
}
