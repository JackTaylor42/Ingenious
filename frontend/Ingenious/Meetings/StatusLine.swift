import SwiftUI

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: Shows phase's symbol and label in one line, in the danger color for .problem and the
///          secondary color otherwise.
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
