import EventKit

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: One event to keep on the calendar: the Ingenious id it was made from, its title and notes, its start
/// and end, and whether it covers the whole day.
private struct CalendarEntry {
    let id: Int
    let title: String
    let notes: String
    let start: Date
    let end: Date
    let isAllDay: Bool
}

/// REQUIRES: Nothing; each member lists its own preconditions.
/// MODIFIES: Nothing; each member lists what it changes.
/// EFFECTS: Adds the one-way calendar export to AppModel: the on/off switch, the choice of device calendar, and
/// the events for meetings and for the user's open tasks that have a due date.
extension AppModel {
    // One shared store, because EventKit objects only work with the store that made them.
    private static let eventStore = EKEventStore()

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the UserDefaults key "calendar <name> <server> <userID>", using 0 when there is no
    /// signed-in user.
    private func calendarKey(_ name: String) -> String { "calendar \(name) \(server) \(userID ?? 0)" }

    /// REQUIRES: Nothing.
    /// MODIFIES: The UserDefaults entry for the signed-in user, when set.
    /// EFFECTS: Maps "<org>/<kind>/<id>" to the identifier of the event made for that meeting or task, or
    /// [:] if none was saved.
    // A later sync finds its own events by these identifiers, so it updates them instead of adding copies and
    // never touches an event the user made.
    private var calendarEvents: [String: String] {
        get { UserDefaults.standard.dictionary(forKey: calendarKey("events")) as? [String: String] ?? [:] }
        set { UserDefaults.standard.set(newValue, forKey: calendarKey("events")) }
    }

    /// REQUIRES: userID and server are set for the signed-in user.
    /// MODIFIES: calendarSyncOn and calendarID.
    /// EFFECTS: Restores the user's saved calendar choice. The switch comes back off if calendar access has
    /// since been taken away in Settings.
    func loadCalendarChoice() {
        calendarSyncOn = UserDefaults.standard.bool(forKey: calendarKey("on")) && EKEventStore.authorizationStatus(for: .event) == .fullAccess
        calendarID = UserDefaults.standard.string(forKey: calendarKey("id"))
    }

    /// REQUIRES: Signed in.
    /// MODIFIES: calendarSyncOn, calendarID and their UserDefaults entries; the events on the device calendar.
    /// EFFECTS: Turning on asks for calendar access. If it is refused, changes nothing and returns a message.
    /// Otherwise keeps the chosen calendar, or the device's default one if none was chosen, and syncs
    /// meetings and tasks. Turning off removes the events made so far. Returns nil on success.
    func setCalendarSync(_ on: Bool) async -> String? {
        if on {
            guard (try? await Self.eventStore.requestFullAccessToEvents()) == true else {
                return "Calendar access is off. Allow it for Ingenious in Settings, then try again."
            }
            calendarID = calendarID ?? Self.eventStore.defaultCalendarForNewEvents?.calendarIdentifier
        } else {
            removeCalendarEvents()
        }
        calendarSyncOn = on
        UserDefaults.standard.set(on, forKey: calendarKey("on"))
        UserDefaults.standard.set(calendarID, forKey: calendarKey("id"))
        syncMeetingEvents()
        syncTaskEvents()
        return nil
    }

    /// REQUIRES: Calendar access has been granted.
    /// MODIFIES: The store's cached calendar list.
    /// EFFECTS: Returns the device calendars that accept new events, ordered by account and then title, so
    /// the user can pick their Google calendar.
    // The store keeps the calendars it fetched first, so a Google account added in Settings meanwhile would
    // not show up without the reset.
    func calendarChoices() -> [EKCalendar] {
        Self.eventStore.reset()
        return Self.eventStore.calendars(for: .event).filter(\.allowsContentModifications).sorted { ($0.source.title, $0.title) < ($1.source.title, $1.title) }
    }

    /// REQUIRES: identifier is the identifier of a device calendar.
    /// MODIFIES: calendarID and its UserDefaults entry; the events on the device calendar.
    /// EFFECTS: Makes that calendar the destination and moves the existing events to it.
    func chooseCalendar(_ identifier: String) {
        calendarID = identifier
        UserDefaults.standard.set(identifier, forKey: calendarKey("id"))
        syncMeetingEvents()
        syncTaskEvents()
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: The events on the device calendar and the saved identifiers, only when sync is on.
    /// EFFECTS: Makes one event per meeting in meetings, starting at the meeting time and lasting one hour,
    /// because the app is not told how long a meeting runs.
    func syncMeetingEvents() {
        syncCalendar("meeting", meetings.map {
            CalendarEntry(id: $0.id, title: $0.title, notes: "Ingenious meeting · \($0.audience.rawValue)", start: $0.time, end: $0.time.addingTimeInterval(3600), isAllDay: false)
        })
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: The events on the device calendar and the saved identifiers, only when sync is on.
    /// EFFECTS: Makes one all-day event on the due date for each task in todoTasks that is assigned to the
    /// signed-in user and has a due date, with the overview and to-dos as its notes.
    func syncTaskEvents() {
        syncCalendar("task", todoTasks.filter { $0.assignees.contains { $0.id == userID } }.compactMap { task in
            task.due.map {
                CalendarEntry(id: task.id, title: "Task: \(task.name)", notes: ([task.overview] + task.toDos.map { "• \($0)" }).filter { !$0.isEmpty }.joined(separator: "\n"), start: $0, end: $0, isAllDay: true)
            }
        })
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: The events on the device calendar made by earlier syncs, and the saved identifiers.
    /// EFFECTS: Removes every event this app made for the signed-in user. Does nothing if calendar access has
    /// been taken away, so the saved identifiers stay for a later cleanup.
    func removeCalendarEvents() {
        guard EKEventStore.authorizationStatus(for: .event) == .fullAccess else { return }
        for identifier in calendarEvents.values {
            if let event = Self.eventStore.event(withIdentifier: identifier) { try? Self.eventStore.remove(event, span: .thisEvent) }
        }
        calendarEvents = [:]
    }

    /// REQUIRES: kind is "meeting" or "task"; entries is the full current list of that kind.
    /// MODIFIES: The events on the device calendar and the saved identifiers, only when sync is on, access is
    /// granted, an organization is selected and the chosen calendar still exists.
    /// EFFECTS: Creates or updates one event per entry, in the chosen calendar, and removes the events made
    /// earlier for entries of this kind and organization that are no longer in the list. Events that did not
    /// change are not saved again. Other kinds and other organizations are left alone. A save that fails is
    /// skipped.
    // Meetings and tasks load separately, so each sync only prunes its own kind; pruning both at once would
    // delete the other kind while its list is still empty.
    private func syncCalendar(_ kind: String, _ entries: [CalendarEntry]) {
        let store = Self.eventStore
        guard calendarSyncOn, EKEventStore.authorizationStatus(for: .event) == .fullAccess, let orgID = currentOrgID else { return }
        // A chosen calendar that is gone (its account was removed) pauses the sync; it must not move the
        // events to the default calendar behind the user's back.
        let chosen = if let calendarID { store.calendar(withIdentifier: calendarID) } else { store.defaultCalendarForNewEvents }
        guard let calendar = chosen else { return }
        let prefix = "\(orgID)/\(kind)/"
        var saved = calendarEvents
        for entry in entries {
            let key = prefix + String(entry.id)
            let event = saved[key].flatMap(store.event(withIdentifier:)) ?? EKEvent(eventStore: store)
            event.calendar = calendar
            event.title = entry.title
            event.notes = entry.notes
            event.startDate = entry.start
            event.endDate = entry.end
            event.isAllDay = entry.isAllDay
            if event.isNew || event.hasChanges, (try? store.save(event, span: .thisEvent)) == nil { continue }
            saved[key] = event.eventIdentifier
        }
        let live = Set(entries.map { prefix + String($0.id) })
        for (key, identifier) in saved where key.hasPrefix(prefix) && !live.contains(key) {
            if let event = store.event(withIdentifier: identifier) { try? store.remove(event, span: .thisEvent) }
            saved[key] = nil
        }
        calendarEvents = saved
    }
}
