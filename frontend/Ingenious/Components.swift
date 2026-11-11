import SwiftUI

extension Date {
    var shortDay: String { formatted(.dateTime.month(.abbreviated).day()) }
    var dayAndTime: String { "\(shortDay), \(formatted(date: .omitted, time: .shortened))" }
}

struct Band: View {
    let title: String
    var body: some View {
        Text(title)
            .font(.labelSection)
            .foregroundStyle(Color.textSecondary)
            .frame(maxWidth: .infinity, alignment: .leading)
            .listRowBackground(Color.surfaceGrouped)
            .listRowSeparator(.hidden)
            .listRowInsets(EdgeInsets(top: 14, leading: 16, bottom: 6, trailing: 16))
    }
}

struct TagLabel: View {
    let title: String
    var body: some View {
        Text(title)
            .font(.caption)
            .foregroundStyle(Color.textTag)
            .padding(.horizontal, 8)
            .padding(.vertical, 2)
            .background(Color.surfaceTag, in: .rect(cornerRadius: 6))
    }
}

struct FailureLine: View {
    let detail: String
    var body: some View {
        Text(detail)
            .font(.metaMedium)
            .foregroundStyle(Color.textDanger)
    }
}

struct LabeledValue<Action: View>: View {
    let label: String
    let lines: [String]
    @ViewBuilder var action: Action

    var body: some View {
        HStack(alignment: .center) {
            VStack(alignment: .leading, spacing: 2) {
                Text(label).font(.labelSection).foregroundStyle(Color.textSecondary)
                ForEach(lines, id: \.self) { Text($0).font(.bodyRegular).foregroundStyle(Color.textPrimary) }
            }
            Spacer()
            action
        }
    }
}

struct ValueRow: View {
    let title: String
    var value: String?
    var titleColor = Color.textPrimary
    var note: String?

    var body: some View {
        HStack {
            VStack(alignment: .leading, spacing: 3) {
                Text(title).font(.bodyStrong).foregroundStyle(titleColor)
                if let note { Text(note).font(.caption).foregroundStyle(Color.textSecondary) }
            }
            Spacer()
            if let value { Text(value).font(.bodyRegular).foregroundStyle(Color.textSecondary) }
        }
    }
}

struct TaskRow: View {
    @Environment(AppModel.self) private var model
    let task: TaskItem
    var showsState = false

    private var isOverdue: Bool {
        task.state == .todo && (task.due.map { $0 < Calendar.current.startOfDay(for: .now) } ?? false)
    }
    private var dueText: String? {
        task.due.map { (isOverdue ? "Overdue " : "Due ") + $0.shortDay }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 3) {
            HStack(spacing: 8) {
                Text(task.name).font(.bodyStrong).foregroundStyle(Color.textPrimary)
                if model.isNewToMe(task) { TagLabel(title: "For you") }
            }
            HStack(spacing: 5) {
                if showsState {
                    Image(systemName: task.state == .completed ? "checkmark.circle.fill" : "circle")
                        .font(.caption)
                        .foregroundStyle(Color.textSecondary)
                }
                if showsState {
                    Text(task.state.rawValue + (dueText == nil ? "" : " ·")).font(.metaRegular).foregroundStyle(Color.textSecondary)
                }
                if let dueText {
                    Text(dueText).font(.metaRegular).foregroundStyle(isOverdue ? Color.textDanger : Color.textSecondary)
                }
            }
            HStack(spacing: 7) {
                Text(task.assignees.isEmpty ? "No one assigned" : model.shortNames(task.assignees))
                    .font(.caption)
                    .foregroundStyle(Color.textSecondary)
                if task.audience == .executives { TagLabel(title: Audience.executives.rawValue) }
            }
        }
        .padding(.vertical, 2)
    }
}

struct StatusLine: View {
    let phase: MeetingPhase
    var body: some View {
        HStack(spacing: 5) {
            Image(systemName: phase.symbol)
            Text(phase.rawValue)
        }
        .font(.metaRegular)
        .foregroundStyle(phase == .problem ? Color.textDanger : Color.textSecondary)
    }
}

// The API reports only pending, ready or error, so progress can't show a percentage.
struct IndeterminateBar: View {
    @State private var offset: CGFloat = -1

    var body: some View {
        GeometryReader { proxy in
            Capsule().fill(Color.controlTrack)
                .overlay(alignment: .leading) {
                    Capsule().fill(Color.textAccent)
                        .frame(width: proxy.size.width * 0.33)
                        .offset(x: offset * proxy.size.width)
                }
                .clipShape(.capsule)
        }
        .frame(height: 6)
        .onAppear {
            withAnimation(.linear(duration: 1.4).repeatForever(autoreverses: false)) { offset = 1 }
        }
    }
}

// Loads before showing its content, and offers a retry with the server's explanation when loading fails.
struct LoadGate<Content: View>: View {
    let load: () async -> APIError?
    @ViewBuilder var content: Content
    @State private var loaded = false
    @State private var failure: String?

    var body: some View {
        if loaded {
            content
        } else if let failure {
            VStack(spacing: 8) {
                Text("Couldn't load this.").font(.bodyRegular).foregroundStyle(Color.textPrimary)
                Text(failure).font(.metaRegular).foregroundStyle(Color.textSecondary).multilineTextAlignment(.center)
                Button("Try again") { self.failure = nil }
                    .font(.bodyStrong)
                    .buttonStyle(.bordered)
                    .padding(.top, 8)
            }
            .padding(16)
            .frame(maxWidth: .infinity, maxHeight: .infinity)
        } else {
            ProgressView("Loading…")
                .font(.metaRegular)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .task {
                    failure = await load()?.detail
                    loaded = failure == nil
                }
        }
    }
}

struct UnavailableScreen: View {
    var body: some View {
        ContentUnavailableView {
            Text("This isn't available.").font(.bodyStrong)
        } description: {
            Text("It may have been removed, or you may not have access to it.").font(.metaRegular)
        }
    }
}

// Tapping anywhere outside a text field puts the keyboard away. It sits on the window so it covers every
// screen and sheet, and lets the tap through so buttons and rows still respond.
final class KeyboardDismissal: NSObject, UIGestureRecognizerDelegate {
    static let shared = KeyboardDismissal()

    func install() {
        for case let scene as UIWindowScene in UIApplication.shared.connectedScenes {
            for window in scene.windows where !(window.gestureRecognizers ?? []).contains(where: { $0.delegate === self }) {
                let tap = UITapGestureRecognizer(target: window, action: #selector(UIView.endEditing(_:)))
                tap.cancelsTouchesInView = false
                tap.delegate = self
                window.addGestureRecognizer(tap)
            }
        }
    }

    // A tap inside a text field moves the cursor there instead of closing the keyboard.
    func gestureRecognizer(_ gestureRecognizer: UIGestureRecognizer, shouldReceive touch: UITouch) -> Bool {
        !sequence(first: touch.view, next: { $0?.superview }).contains { $0 is UITextField || $0 is UITextView }
    }

    func gestureRecognizer(_ gestureRecognizer: UIGestureRecognizer, shouldRecognizeSimultaneouslyWith other: UIGestureRecognizer) -> Bool {
        true
    }
}
