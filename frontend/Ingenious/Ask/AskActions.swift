import Foundation

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: Adds the chat call to AppModel: ask(_:) to send a question and streamAnswer(_:onText:) to read
///          the server-sent event reply.
extension AppModel {
    // MARK: Ask

    /// REQUIRES: Signed in; chat is not cleared before the call returns (a 401 reply clears it).
    /// MODIFIES: chat, chatNotice, isAnswering; the server's chat data (POST /chat); session state on 401.
    /// EFFECTS: If an answer is already streaming, sets chatNotice and returns. Otherwise appends the
    ///          question and an empty answer line to chat, then appends streamed text to that line. On
    ///          failure sets the line's failure to the error's detail, or to "This answer couldn't be
    ///          finished. Try again." for non-API errors.
    func ask(_ prompt: String) async {
        guard !isAnswering else {
            chatNotice = "You're still waiting on an answer. Try again when it finishes."
            return
        }
        chatNotice = nil
        isAnswering = true
        defer { isAnswering = false }
        chat.append(ChatLine(isQuestion: true, text: prompt))
        chat.append(ChatLine(isQuestion: false, text: ""))
        let index = chat.count - 1
        do {
            try await streamAnswer(prompt) { chat[index].text += $0 }
        } catch let error as APIError {
            chat[index].failure = error.detail
        } catch {
            chat[index].failure = "This answer couldn't be finished. Try again."
        }
    }

    /// REQUIRES: Signed in; onText is safe to call once per received text event.
    /// MODIFIES: The server's chat data (POST /chat); whatever onText changes; session state on a 401 reply.
    /// EFFECTS: Sends prompt and the device timezone to chat and calls onText with the data of each
    ///          text event, joining multi-line data with newlines. Returns on the "done" event or when
    ///          the stream ends. Throws an APIError for an "error" event, a non-200 status (401 also ends
    ///          the session), or if signed out.
    ///          Network errors from URLSession also propagate.
    // POST /chat replies with server-sent events: plain text chunks, then an optional error event, then done.
    private func streamAnswer(_ prompt: String, onText: (String) -> Void) async throws {
        // Tool rounds can leave the stream silent for most of the agent's 120-second budget, longer than the default 60-second idle limit.
        guard let userID, var request = request("chat", ["user_id": userID, "args": ["prompt": prompt, "timezone": TimeZone.current.identifier]], timeout: 150) else { throw APIError("Sign in again.") }
        request.setValue("text/event-stream", forHTTPHeaderField: "Accept")
        let (bytes, response) = try await URLSession.shared.bytes(for: request)
        guard (response as? HTTPURLResponse)?.statusCode == 200 else {
            var body = Data()
            for try await byte in bytes { body.append(byte) }
            let status = (response as? HTTPURLResponse)?.statusCode
            if status == 401 { endSession(notice: "Your session ended. Sign in again.") }
            throw Self.failure(in: body, status: status)
        }
        // AsyncBytes.lines drops blank lines, and a blank line is what ends each event, so lines are split by hand.
        var line: [UInt8] = []
        var event = "message"
        var data: [String] = []
        for try await byte in bytes {
            guard byte == UInt8(ascii: "\n") else {
                line.append(byte)
                continue
            }
            let text = String(decoding: line.last == UInt8(ascii: "\r") ? line.dropLast() : line[...], as: UTF8.self)
            line = []
            if text.isEmpty {
                switch event {
                case "error": throw APIError(data.joined(separator: "\n"))
                case "done": return
                default: onText(data.joined(separator: "\n"))
                }
                event = "message"
                data = []
            } else if text.hasPrefix("event:") {
                event = text.dropFirst(6).trimmingCharacters(in: .whitespaces)
            } else if text.hasPrefix("data:") {
                let value = text.dropFirst(5)
                data.append(String(value.hasPrefix(" ") ? value.dropFirst() : value))
            }
        }
    }
}
