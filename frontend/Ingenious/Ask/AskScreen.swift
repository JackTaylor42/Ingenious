import SwiftUI

/// REQUIRES: AppModel in the environment; signed in.
/// MODIFIES: AppModel chat, chatNotice and isAnswering, and the server's chat data, through ask; clears its
///           prompt field when a question is sent.
/// EFFECTS: Shows the chat as question and answer bubbles, a hint when empty, and chatNotice. Offers a
///          prompt field and an Ask button, disabled while the prompt is blank. Scrolls to the newest line
///          as its text grows.
struct AskScreen: View {
    @Environment(AppModel.self) private var model
    @State private var prompt = ""

    var body: some View {
        VStack(spacing: 0) {
            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 12) {
                        if model.chat.isEmpty {
                            Text("Ask about tasks, meetings, and the organization.")
                                .font(.metaRegular).foregroundStyle(Color.textSecondary)
                        }
                        ForEach(model.chat) { line in
                            bubble(line).id(line.id)
                        }
                        if let notice = model.chatNotice { FailureLine(detail: notice) }
                    }
                    .padding(16)
                }
                .onChange(of: model.chat.last?.text) {
                    if let last = model.chat.last { proxy.scrollTo(last.id, anchor: .bottom) }
                }
            }
            HStack(spacing: 8) {
                TextField("Ask a question", text: $prompt, axis: .vertical)
                    .font(.bodyRegular)
                    .lineLimit(1...4)
                    .padding(.horizontal, 12)
                    .padding(.vertical, 9)
                    .background(Color.surfaceGrouped, in: .rect(cornerRadius: 12))
                Button("Ask") {
                    let text = prompt
                    prompt = ""
                    Task { await model.ask(text) }
                }
                .font(.bodyStrong)
                .disabled(prompt.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
            }
            .padding(.horizontal, 16)
            .padding(.vertical, 8)
        }
        .navigationTitle("Ask")
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns a view for one chat line. Shows its text in a rounded bubble, "Answering…" while an
    ///          answer is empty, and answers with inline Markdown. Shows line.failure below. Omits the bubble
    ///          when the text is empty and a failure is set.
    private func bubble(_ line: ChatLine) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            if !line.text.isEmpty || line.failure == nil {
                Text(line.text.isEmpty ? AttributedString("Answering…") : line.isQuestion ? AttributedString(line.text) : answer(line.text))
                    .font(.bodyRegular)
                    .foregroundStyle(line.text.isEmpty ? Color.textSecondary : Color.textPrimary)
                    .padding(.horizontal, 14)
                    .padding(.vertical, 12)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .background(line.isQuestion ? Color.surfaceTag : Color.surfaceGrouped, in: .rect(cornerRadius: 12))
            }
            if let failure = line.failure { FailureLine(detail: failure) }
        }
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns text as an AttributedString parsed as inline Markdown with whitespace preserved.
    ///          Returns the unparsed text if parsing fails.
    // The agent writes Markdown emphasis; inline parsing keeps its own line breaks, and an unclosed marker mid-stream stays literal until it closes.
    private func answer(_ text: String) -> AttributedString {
        (try? AttributedString(markdown: text, options: .init(interpretedSyntax: .inlineOnlyPreservingWhitespace))) ?? AttributedString(text)
    }
}
