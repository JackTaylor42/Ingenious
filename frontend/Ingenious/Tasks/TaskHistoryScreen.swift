import SwiftUI

/// REQUIRES: AppModel in the environment; taskID is a task in the current organization; taskName is its name.
/// MODIFIES: Nothing.
/// EFFECTS: Loads the task's snapshots with model.taskHistory and lists them newest first. Each entry shows
/// what changed from the next older snapshot (the oldest shows its creation summary), its source, and a
/// Current tag on the first. Tapping an entry expands its full fields.
struct HistoryScreen: View {
    @Environment(AppModel.self) private var model
    let taskID: Int
    let taskName: String
    @State private var history: [Snapshot] = []
    @State private var expanded: Set<Int> = []

    var body: some View {
        LoadGate(load: reload) {
            // The API lists the newest snapshot first, so each entry's previous state is the one after it.
            List {
                Text(taskName).font(.titleSmall).foregroundStyle(Color.textPrimary)
                    .listRowSeparator(.hidden)
                ForEach(Array(history.enumerated()), id: \.element.id) { index, entry in
                    entryRow(entry, previous: history.indices.contains(index + 1) ? history[index + 1] : nil, isCurrent: index == 0)
                }
            }
            .listStyle(.plain)
        }
        .navigationTitle("History")
        .navigationBarTitleDisplayMode(.inline)
    }

    /// REQUIRES: AppModel in the environment; taskID names an existing task.
    /// MODIFIES: The history state.
    /// EFFECTS: Calls model.taskHistory(taskID) and stores the snapshots on success. Returns nil, or the
    /// APIError on failure.
    private func reload() async -> APIError? {
        let result = await model.taskHistory(taskID)
        if case let .success(history) = result { self.history = history }
        return result.failure
    }

    /// REQUIRES: previous is the snapshot recorded just before entry, or nil if entry is the oldest.
    /// MODIFIES: expanded, which gains or loses entry.id when the row is tapped.
    /// EFFECTS: Returns a button row for entry showing the changes from previous (or the creation summary if
    /// previous is nil), the source line, a Current tag if isCurrent, and the full details while expanded.
    private func entryRow(_ entry: Snapshot, previous: Snapshot?, isCurrent: Bool) -> some View {
        Button {
            if expanded.remove(entry.id) == nil { expanded.insert(entry.id) }
        } label: {
            VStack(alignment: .leading, spacing: 3) {
                HStack {
                    VStack(alignment: .leading, spacing: 3) {
                        if let previous {
                            ForEach(changes(from: previous, to: entry), id: \.self) {
                                Text($0).font(.bodyStrong).foregroundStyle(Color.textPrimary)
                            }
                        } else {
                            Text("Created: \(entry.recorded.shortDay)").font(.emphasisCreated).foregroundStyle(Color.textPrimary)
                            Text(createdSummary(entry)).font(.bodyStrong).foregroundStyle(Color.textPrimary)
                        }
                    }
                    Spacer()
                    Image(systemName: expanded.contains(entry.id) ? "chevron.up" : "chevron.down")
                        .font(.footnote.weight(.semibold))
                        .foregroundStyle(Color.iconChevron)
                }
                HStack(spacing: 8) {
                    Text(source(entry)).font(.caption).foregroundStyle(Color.textSecondary)
                    if isCurrent { TagLabel(title: "Current") }
                }
                if expanded.contains(entry.id) { details(entry).padding(.top, 8) }
            }
        }
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns entry's state, "Due: <day>" if it has a due date and "People: <names>" if it has
    /// assignees, joined with " · ".
    private func createdSummary(_ entry: Snapshot) -> String {
        let due = entry.due.map { "Due: \($0.shortDay)" }
        let people = entry.assignees.isEmpty ? nil : "People: \(model.shortNames(entry.assignees))"
        return ([entry.state.rawValue, due, people].compactMap(\.self)).joined(separator: " · ")
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns "Edited by <editor name> · <day>" if entry has an editor, else
    /// "<meeting title> · <day>" ("From a meeting" when the title is missing).
    private func source(_ entry: Snapshot) -> String {
        let day = entry.recorded.shortDay
        if let editor = entry.editor { return "Edited by \(editor.fullName) · \(day)" }
        return "\(entry.meetingTitle ?? "From a meeting") · \(day)"
    }

    /// REQUIRES: old is the snapshot recorded just before new.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns one line per differing field (name, state, overview, due date, to-dos, audience,
    /// assignees), or ["No changes"] if none differ.
    private func changes(from old: Snapshot, to new: Snapshot) -> [String] {
        var lines: [String] = []
        if old.name != new.name { lines.append("Name: \(new.name)") }
        if old.state != new.state { lines.append("State: \(old.state.rawValue) → \(new.state.rawValue)") }
        if old.overview != new.overview { lines.append("Overview updated") }
        if old.due != new.due { lines.append("Due date: \(old.due?.shortDay ?? "None") → \(new.due?.shortDay ?? "None")") }
        if old.toDos != new.toDos { lines.append("To-dos updated") }
        if old.audience != new.audience { lines.append("Who can see this: \(new.audience.rawValue)") }
        if Set(old.assignees.map(\.id)) != Set(new.assignees.map(\.id)) {
            lines.append("People: \(new.assignees.isEmpty ? "No one" : model.shortNames(new.assignees))")
        }
        return lines.isEmpty ? ["No changes"] : lines
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns a view listing entry's State, Overview, Due date, To-dos and People, with "None" or
    /// "No one" for empty values.
    private func details(_ entry: Snapshot) -> some View {
        let fields: [(String, String)] = [
            ("State", entry.state.rawValue),
            ("Overview", entry.overview.isEmpty ? "None" : entry.overview),
            ("Due date", entry.due?.shortDay ?? "None"),
            ("To-dos", entry.toDos.isEmpty ? "None" : entry.toDos.joined(separator: "\n")),
            ("People", entry.assignees.isEmpty ? "No one" : model.names(entry.assignees)),
        ]
        return VStack(alignment: .leading, spacing: 6) {
            ForEach(fields, id: \.0) { field in
                VStack(alignment: .leading, spacing: 1) {
                    Text(field.0).font(.labelSection).foregroundStyle(Color.textSecondary)
                    Text(field.1).font(.metaRegular).foregroundStyle(Color.textPrimary).multilineTextAlignment(.leading)
                }
            }
        }
    }
}
