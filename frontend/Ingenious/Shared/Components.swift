import SwiftUI

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: Adds display strings for a date, formatted for the user's locale and time zone.
extension Date {
    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the abbreviated month and day, such as "Nov 13".
    var shortDay: String { formatted(.dateTime.month(.abbreviated).day()) }
    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns shortDay, a comma and the short time of day, such as "Nov 13, 2:30 PM".
    var dayAndTime: String { "\(shortDay), \(formatted(date: .omitted, time: .shortened))" }
}

/// REQUIRES: Placed inside a List, since it sets list row modifiers.
/// MODIFIES: Nothing.
/// EFFECTS: Shows title as a left-aligned section label on a grouped-surface row with no separator.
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

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: Shows title as a small caption on a rounded tag background.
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

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: Shows detail, an error message, as red text.
struct FailureLine: View {
    let detail: String
    var body: some View {
        Text(detail)
            .font(.metaMedium)
            .foregroundStyle(Color.textDanger)
    }
}

/// REQUIRES: lines has no duplicate strings, because the strings are the ForEach ids.
/// MODIFIES: Nothing.
/// EFFECTS: Shows label as a small heading above one text line per entry of lines, and action at the end.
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

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: Shows title in titleColor, an optional note under it and an optional value at the trailing edge.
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

/// REQUIRES: Nothing.
/// MODIFIES: Its own @State offset, which it animates from -1 to 1 repeatedly once the bar appears.
/// EFFECTS: Shows a 6 pt track with a capsule one third of its width sliding across it in a 1.4 s loop.
// The API reports only pending, ready or error, so progress can't show a percentage.
struct IndeterminateBar: View {
    @State private var offset: CGFloat = -1

    var body: some View {
        Capsule().fill(Color.controlTrack)
            .frame(height: 6)
            .overlay(alignment: .leading) {
                Capsule().fill(Color.textAccent)
                    .visualEffect { [offset] capsule, track in
                        capsule.scaleEffect(x: 0.33, anchor: .leading).offset(x: offset * track.size.width)
                    }
            }
            .clipShape(.capsule)
            .onAppear {
                withAnimation(.linear(duration: 1.4).repeatForever(autoreverses: false)) { offset = 1 }
            }
    }
}

/// REQUIRES: load returns nil when it succeeds and an APIError when it fails.
/// MODIFIES: Its own @State (loaded, failure), plus whatever state load changes.
/// EFFECTS: Runs load when first shown, with a progress view. Shows content once load returns nil;
/// otherwise shows the APIError detail and a Try again button that runs load again.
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

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: Shows an empty-state message saying the item may have been removed or is not accessible.
struct UnavailableScreen: View {
    var body: some View {
        ContentUnavailableView {
            Text("This isn't available.").font(.bodyStrong)
        } description: {
            Text("It may have been removed, or you may not have access to it.").font(.metaRegular)
        }
    }
}
