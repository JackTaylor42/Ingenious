import EventKit
import SwiftUI

/// REQUIRES: AppModel in the environment; used inside a List, since it adds list row modifiers.
/// MODIFIES: Its own @State (calendars, failure); through model, calendarSyncOn, calendarID and the events on
/// the device calendar.
/// EFFECTS: Shows a Calendar band, a switch that puts meetings and the user's tasks with a due date on a device
/// calendar, a picker for that calendar while the switch is on, and a note on what is copied. Shows the
/// message when calendar access is refused. The picker's list is read again when the switch turns on and
/// whenever the device's calendars change.
// Google Calendar is reached through the phone: once the Google account is added in Settings, its calendar
// appears in the picker and the phone's own sync carries the events to Google.
struct CalendarSection: View {
    @Environment(AppModel.self) private var model
    @State private var calendars: [(id: String, name: String)] = []
    @State private var failure: String?

    var body: some View {
        Band(title: "Calendar")
        Toggle("Add to my calendar", isOn: Binding(get: { model.calendarSyncOn }, set: { on in Task { failure = await model.setCalendarSync(on) } }))
            .font(.bodyStrong)
            .foregroundStyle(Color.textPrimary)
            .task(id: model.calendarSyncOn) { await keepCalendarsCurrent() }
        // The row is drawn here instead of by a Picker: a Picker shown right after the permission prompt left its
        // chosen-name label blank until the user picked something.
        if model.calendarSyncOn, !calendars.isEmpty {
            Menu {
                Picker("Calendar", selection: Binding(get: { model.calendarID ?? "" }, set: { model.chooseCalendar($0) })) {
                    ForEach(calendars, id: \.id) { Text($0.name).tag($0.id) }
                }
            } label: {
                HStack {
                    Text("Calendar").foregroundStyle(Color.textPrimary)
                    Spacer()
                    Text(calendars.first { $0.id == model.calendarID }?.name ?? "Choose").foregroundStyle(Color.textAccent)
                    Image(systemName: "chevron.up.chevron.down").font(.footnote.weight(.semibold)).foregroundStyle(Color.textAccent)
                }
                .font(.bodyRegular)
            }
        }
        Text("Puts meetings, and your tasks that have a due date, on a calendar on this phone. To see them in Google Calendar, add your Google account in Settings under Calendar, then choose its calendar here. Executives-only titles are copied too, so avoid a calendar you share. Turning this off removes what Ingenious added.")
            .font(.metaRegular).foregroundStyle(Color.textSecondary)
            .listRowSeparator(.hidden)
        if let failure { FailureLine(detail: failure) }
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: calendars.
    /// EFFECTS: While calendar sync is on, fills calendars with the device calendars the user can pick, then
    /// refills it every time the device reports a calendar change. Returns when sync is off or the task ends.
    // Right after access is granted the first render has no calendars yet, and an account added in Settings
    // changes the list while the screen is open, so the list can't be read just once.
    private func keepCalendarsCurrent() async {
        guard model.calendarSyncOn else { return }
        calendars = pickableCalendars()
        for await _ in NotificationCenter.default.notifications(named: .EKEventStoreChanged) { calendars = pickableCalendars() }
    }

    /// REQUIRES: Calendar access has been granted.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns each pickable device calendar's identifier and its "title (account)" label.
    private func pickableCalendars() -> [(id: String, name: String)] {
        model.calendarChoices().map { (id: $0.calendarIdentifier, name: "\($0.title) (\($0.source.title))") }
    }
}
