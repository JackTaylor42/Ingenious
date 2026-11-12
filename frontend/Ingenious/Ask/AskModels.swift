import Foundation

/// REQUIRES: Nothing. It is built by the app, not decoded from JSON.
/// MODIFIES: Nothing.
/// EFFECTS: One line of the chat transcript: a unique id, whether it is the user's question or the
///          assistant's answer, its text (appended to while an answer streams in), and an optional failure.
struct ChatLine: Identifiable {
    let id = UUID()
    let isQuestion: Bool
    var text: String
    var failure: String?
}
