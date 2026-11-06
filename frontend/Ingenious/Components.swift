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
    let task: OrgTask
    var showsState = false

    private var snapshot: Snapshot { task.current }
    private var isOverdue: Bool {
        snapshot.state == .todo && (snapshot.due.map { $0 < AppModel.today } ?? false)
    }
    private var dueText: String? {
        snapshot.due.map { (isOverdue ? "Overdue " : "Due ") + $0.shortDay }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 3) {
            HStack(spacing: 8) {
                Text(snapshot.name).font(.bodyStrong).foregroundStyle(Color.textPrimary)
                if model.isNewToMe(task) { TagLabel(title: "For you") }
            }
            HStack(spacing: 5) {
                if showsState {
                    Image(systemName: snapshot.state == .completed ? "checkmark.circle.fill" : "circle")
                        .font(.caption)
                        .foregroundStyle(Color.textSecondary)
                }
                if showsState {
                    Text(snapshot.state.rawValue + (dueText == nil ? "" : " ·")).font(.metaRegular).foregroundStyle(Color.textSecondary)
                }
                if let dueText {
                    Text(dueText).font(.metaRegular).foregroundStyle(isOverdue ? Color.textDanger : Color.textSecondary)
                }
            }
            HStack(spacing: 7) {
                Text(snapshot.assignees.isEmpty ? "No one assigned" : model.shortNames(snapshot.assignees))
                    .font(.caption)
                    .foregroundStyle(Color.textSecondary)
                if snapshot.audience == .executives { TagLabel(title: Audience.executives.rawValue) }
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

// Sample loads stand in for the network until the information APIs exist.
struct LoadGate<Content: View>: View {
    @Environment(AppModel.self) private var model
    @ViewBuilder var content: Content
    @State private var phase = Phase.loading

    private enum Phase { case loading, failed, loaded }

    var body: some View {
        switch phase {
        case .loaded:
            content
        case .loading:
            ProgressView("Loading…")
                .font(.metaRegular)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .task { await load() }
        case .failed:
            VStack(spacing: 16) {
                Text("Couldn't load this.").font(.bodyRegular).foregroundStyle(Color.textPrimary)
                Button("Try again") { phase = .loading }
                    .font(.bodyStrong)
                    .buttonStyle(.bordered)
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
        }
    }

    private func load() async {
        try? await Task.sleep(for: .milliseconds(250))
        phase = model.nextLoadFails ? .failed : .loaded
        model.nextLoadFails = false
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
