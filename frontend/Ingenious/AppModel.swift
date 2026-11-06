import Foundation
import Observation

enum Position: String {
    case member = "Member", executive = "Executive", leader = "Leader"
    var canEdit: Bool { self != .member }
}

enum Audience: String, CaseIterable, Identifiable {
    case everyone = "Everyone", executives = "Executives only"
    var id: Self { self }
}

enum TaskState: String {
    case todo = "Todo", completed = "Completed"
}

enum FileStatus {
    case pending, ready, error
}

enum MeetingPhase: String {
    case waiting = "Waiting", downloading = "Downloading", processing = "Processing", ready = "Ready", problem = "Problem"

    var symbol: String {
        switch self {
        case .waiting: "clock"
        case .downloading, .processing: "arrow.triangle.2.circlepath"
        case .ready: "checkmark.circle"
        case .problem: "exclamationmark.triangle"
        }
    }
}

struct Person: Identifiable, Hashable {
    let id: Int
    let userName: String?
    let firstName: String?
    let lastName: String?

    var fullName: String {
        guard let firstName, let lastName else { return "Deleted user" }
        return "\(firstName) \(lastName)".capitalized
    }
    var shortName: String { firstName?.capitalized ?? "Deleted user" }
}

struct Snapshot: Identifiable {
    var id: Int
    var name: String
    var audience: Audience
    var state: TaskState
    var overview: String
    var due: Date?
    var toDos: [String]
    var assignees: [Int]
    var meetingID: Int?
    var editorID: Int?
    var recorded: Date
}

struct OrgTask: Identifiable {
    let id: Int
    let orgID: Int
    var history: [Snapshot]
    var current: Snapshot { history[history.count - 1] }
}

struct NotApplied: Identifiable {
    let id = UUID()
    let taskName: String?
    let message: String
}

struct Meeting: Identifiable {
    let id: Int
    let orgID: Int
    let title: String
    let time: Date
    let hasHappened: Bool
    var audience: Audience
    let transcriptStatus: FileStatus
    let summaryStatus: FileStatus
    let registeredBy: Int
    var topics: [String]?
    var decisions: [String]?
    var peopleMentioned: [String]?
    var errorReason: String?
    var notApplied: [NotApplied]?
    var tasksCreated = 0
    var tasksUpdated = 0

    var phase: MeetingPhase {
        if transcriptStatus == .error || summaryStatus == .error { return .problem }
        if summaryStatus == .ready { return .ready }
        if !hasHappened { return .waiting }
        return transcriptStatus == .pending ? .downloading : .processing
    }
}

struct Organization: Identifiable {
    let id: Int
    var name: String
    var leaderID: Int
    var executives: Set<Int>
    var members: Set<Int>
    var everyone: Set<Int> { executives.union(members) }
}

struct ChatLine: Identifiable {
    let id = UUID()
    let isQuestion: Bool
    var text: String
    var failed = false
}

private func day(_ month: Int, _ day: Int, hour: Int = 18) -> Date {
    Calendar.current.date(from: DateComponents(year: 2026, month: month, day: day, hour: hour)) ?? .now
}

@Observable
final class AppModel {
    // Sample data stands in for the information APIs, which aren't implemented yet.
    // Each change below follows the rules in core/implementation/information_description.md.
    static let today = day(10, 16)
    static let nothingChanged = "Nothing was changed."

    var people: [Person] = []
    var organizations: [Organization] = []
    var meetings: [Meeting] = []
    var tasks: [OrgTask] = []
    var currentUserID: Int?
    var currentOrgID: Int?
    var seenAssignments: Set<Int> = []
    var chat: [ChatLine] = []
    var isAnswering = false
    var chatNotice: String?
    var nextChangeFails = false
    var nextLoadFails = false
    var nextAnswerFails = false
    private var nextID = 1000

    init() { reset() }

    func reset() {
        people = [
            Person(id: 1, userName: "alexkim", firstName: "alex", lastName: "kim"),
            Person(id: 2, userName: "samrivera", firstName: "sam", lastName: "rivera"),
            Person(id: 3, userName: "jordanlee", firstName: "jordan", lastName: "lee"),
            Person(id: 4, userName: "priyanair", firstName: "priya", lastName: "nair"),
            Person(id: 5, userName: "caseydiaz", firstName: "casey", lastName: "diaz"),
        ]
        organizations = [
            Organization(id: 1, name: "demo student club", leaderID: 1, executives: [1, 2], members: [3, 4]),
            Organization(id: 2, name: "robotics team", leaderID: 2, executives: [2, 1], members: []),
            Organization(id: 3, name: "photography society", leaderID: 4, executives: [4], members: [1, 3]),
            Organization(id: 4, name: "chess club", leaderID: 4, executives: [4], members: []),
        ]
        meetings = [
            Meeting(id: 1, orgID: 1, title: "Open house planning", time: day(10, 20), hasHappened: false, audience: .everyone, transcriptStatus: .pending, summaryStatus: .pending, registeredBy: 1),
            Meeting(id: 2, orgID: 1, title: "Fundraiser planning", time: day(10, 15), hasHappened: true, audience: .everyone, transcriptStatus: .pending, summaryStatus: .pending, registeredBy: 1),
            Meeting(id: 3, orgID: 1, title: "Weekly exec meeting", time: day(10, 14), hasHappened: true, audience: .executives, transcriptStatus: .ready, summaryStatus: .pending, registeredBy: 2),
            Meeting(id: 4, orgID: 1, title: "Volunteer social", time: day(10, 9), hasHappened: true, audience: .everyone, transcriptStatus: .error, summaryStatus: .pending, registeredBy: 1, errorReason: "The download failed partway, so nothing was uploaded."),
            Meeting(
                id: 5, orgID: 1, title: "General meeting", time: day(10, 7), hasHappened: true, audience: .everyone, transcriptStatus: .ready, summaryStatus: .ready, registeredBy: 1,
                topics: ["Fall recruitment", "Venue for the fundraiser", "T-shirt order"],
                decisions: ["Hold the fundraiser on Oct 23", "Order T-shirts after the budget is confirmed"],
                peopleMentioned: ["Alex Kim", "Jordan Lee", "Sam Rivera"],
                notApplied: [
                    NotApplied(taskName: "Order T-shirts", message: "'Chris' didn't match anyone in the club, so that person wasn't assigned."),
                    NotApplied(taskName: nil, message: "Something said in this meeting couldn't be turned into a task."),
                ],
                tasksCreated: 4
            ),
            Meeting(id: 6, orgID: 2, title: "Build review", time: day(10, 12), hasHappened: true, audience: .everyone, transcriptStatus: .ready, summaryStatus: .ready, registeredBy: 2, topics: nil, decisions: nil, peopleMentioned: nil),
        ]
        tasks = [
            OrgTask(id: 1, orgID: 1, history: [
                Snapshot(id: 1, name: "Book the venue", audience: .everyone, state: .todo, overview: "Alex agreed to look into booking the venue for the fundraiser on Oct 23.", due: day(10, 23), toDos: ["Pay the deposit", "Confirm the date with the venue"], assignees: [1], meetingID: 5, recorded: day(10, 7)),
                Snapshot(id: 2, name: "Book the venue", audience: .everyone, state: .todo, overview: "Alex is booking the venue; the deposit was approved on Oct 14.", due: day(10, 23), toDos: ["Pay the deposit", "Confirm the date with the venue"], assignees: [1], meetingID: 3, recorded: day(10, 14)),
                Snapshot(id: 3, name: "Book the venue", audience: .everyone, state: .todo, overview: "Alex is booking the venue. Final payment is due Oct 20.", due: day(10, 23), toDos: ["Pay the deposit", "Confirm the date with the venue"], assignees: [1], editorID: 2, recorded: day(10, 15)),
            ]),
            OrgTask(id: 2, orgID: 1, history: [
                Snapshot(id: 4, name: "Order T-shirts", audience: .everyone, state: .todo, overview: "Order club T-shirts once the budget is confirmed.", due: day(10, 30), toDos: ["Collect sizes"], assignees: [3], meetingID: 5, recorded: day(10, 7)),
            ]),
            OrgTask(id: 3, orgID: 1, history: [
                Snapshot(id: 5, name: "Confirm the AV rental", audience: .everyone, state: .todo, overview: "Sam is confirming the projector and sound system.", due: day(10, 15), toDos: [], assignees: [2], meetingID: 5, recorded: day(10, 7)),
            ]),
            OrgTask(id: 4, orgID: 1, history: [
                Snapshot(id: 6, name: "Review sponsor contracts", audience: .executives, state: .todo, overview: "Check the sponsor terms before signing.", due: day(11, 4), toDos: [], assignees: [1, 2], meetingID: 3, recorded: day(10, 14)),
            ]),
            OrgTask(id: 5, orgID: 1, history: [
                Snapshot(id: 7, name: "Send the follow-up email", audience: .everyone, state: .todo, overview: "Email the notes to all members.", due: day(10, 9), toDos: [], assignees: [2], meetingID: 5, recorded: day(10, 7)),
                Snapshot(id: 8, name: "Send the follow-up email", audience: .everyone, state: .completed, overview: "Sam sent the follow-up email to all members.", due: day(10, 9), toDos: [], assignees: [2], editorID: 2, recorded: day(10, 9)),
            ]),
            OrgTask(id: 6, orgID: 1, history: [
                Snapshot(id: 9, name: "Print the event flyers", audience: .everyone, state: .todo, overview: "Print flyers for the open house.", due: nil, toDos: [], assignees: [99], meetingID: 404, recorded: day(10, 2)),
                Snapshot(id: 10, name: "Print the event flyers", audience: .everyone, state: .todo, overview: "Print 50 flyers for the open house.", due: nil, toDos: [], assignees: [99], editorID: 99, recorded: day(10, 3)),
            ]),
        ]
        currentUserID = nil
        currentOrgID = nil
        seenAssignments = []
        chat = []
        isAnswering = false
        chatNotice = nil
        nextChangeFails = false
        nextLoadFails = false
        nextAnswerFails = false
    }

    // MARK: Session

    func signIn(_ userID: Int) {
        currentUserID = userID
        // The demo picker labels people by their role in the first organization, so sign-in has to open there.
        currentOrgID = memberships.first { $0.org.id == 1 }?.org.id ?? memberships.first?.org.id
        seenAssignments = []
    }

    func signOut() {
        currentUserID = nil
        currentOrgID = nil
        chat = []
        chatNotice = nil
    }

    var me: Person? { people.first { $0.id == currentUserID } }
    var currentOrg: Organization? { organizations.first { $0.id == currentOrgID } }
    var myPosition: Position { currentOrg.flatMap { position(of: currentUserID ?? -1, in: $0) } ?? .member }

    func person(_ id: Int) -> Person {
        people.first { $0.id == id } ?? Person(id: id, userName: nil, firstName: nil, lastName: nil)
    }

    func position(of userID: Int, in org: Organization) -> Position? {
        if org.leaderID == userID { return .leader }
        if org.executives.contains(userID) { return .executive }
        return org.members.contains(userID) ? .member : nil
    }

    var memberships: [(org: Organization, position: Position)] {
        let rank: [Position: Int] = [.leader: 0, .executive: 1, .member: 2]
        return organizations
            .compactMap { org in position(of: currentUserID ?? -1, in: org).map { (org: org, position: $0) } }
            .sorted { (rank[$0.position] ?? 3, $0.org.name) < (rank[$1.position] ?? 3, $1.org.name) }
    }

    func roster() -> [(person: Person, position: Position)] {
        guard let currentOrg else { return [] }
        let rank: [Position: Int] = [.leader: 0, .executive: 1, .member: 2]
        return currentOrg.everyone
            .compactMap { id in position(of: id, in: currentOrg).map { (person: person(id), position: $0) } }
            .sorted { (rank[$0.position] ?? 3, $0.person.fullName) < (rank[$1.position] ?? 3, $1.person.fullName) }
    }

    func names(_ ids: [Int]) -> String {
        ids.map { person($0).fullName }.sorted().joined(separator: ", ")
    }

    func shortNames(_ ids: [Int]) -> String {
        let all = ids.map { person($0).shortName }.sorted()
        return all.count > 2 ? all.prefix(2).joined(separator: ", ") + " +\(all.count - 2)" : all.joined(separator: ", ")
    }

    private func failIfRequested() -> Bool {
        defer { nextChangeFails = false }
        return nextChangeFails
    }

    private func newID() -> Int {
        nextID += 1
        return nextID
    }

    // MARK: Tasks

    func canSee(_ audience: Audience) -> Bool { audience == .everyone || myPosition.canEdit }

    func task(_ id: Int) -> OrgTask? {
        tasks.first { $0.id == id && $0.orgID == currentOrgID && canSee($0.current.audience) }
    }

    func listedTasks(mine: Bool) -> (todo: [OrgTask], completed: [OrgTask]) {
        let visible = tasks.filter {
            $0.orgID == currentOrgID && canSee($0.current.audience) && (!mine || $0.current.assignees.contains(currentUserID ?? -1))
        }
        func group(_ state: TaskState, _ earlierFirst: Bool) -> [OrgTask] {
            visible.filter { $0.current.state == state }.sorted {
                switch ($0.current.due, $1.current.due) {
                case let (a?, b?) where a != b: earlierFirst ? a < b : a > b
                case (_?, nil): true
                case (nil, _?): false
                default: $0.id < $1.id
                }
            }
        }
        return (group(.todo, true), group(.completed, false))
    }

    func isNewToMe(_ task: OrgTask) -> Bool {
        task.current.assignees.contains(currentUserID ?? -1) && !seenAssignments.contains(task.id)
    }

    var unseenAssignmentCount: Int {
        listedTasks(mine: true).todo.filter(isNewToMe).count
    }

    @discardableResult
    private func appendSnapshot(_ taskID: Int, _ change: (inout Snapshot) -> Void) -> Bool {
        guard let index = tasks.firstIndex(where: { $0.id == taskID }) else { return false }
        var next = tasks[index].current
        next.id = newID()
        next.meetingID = nil
        next.editorID = currentUserID
        next.recorded = Self.today
        change(&next)
        tasks[index].history.append(next)
        return true
    }

    func createTask(name: String, audience: Audience, overview: String, due: Date?, toDos: [String], assignees: [Int]) -> Result<Int, EditFailure> {
        if failIfRequested() { return .failure(EditFailure(Self.nothingChanged)) }
        if let blocked = ineligible(assignees, audience) {
            return .failure(EditFailure("\(person(blocked).fullName) can't be assigned to an executives-only task."))
        }
        guard let currentOrgID else { return .failure(EditFailure(Self.nothingChanged)) }
        let id = newID()
        let first = Snapshot(id: newID(), name: name.trimmingCharacters(in: .whitespacesAndNewlines), audience: audience, state: .todo, overview: overview, due: due, toDos: toDos, assignees: assignees, editorID: currentUserID, recorded: Self.today)
        tasks.append(OrgTask(id: id, orgID: currentOrgID, history: [first]))
        return .success(id)
    }

    private func ineligible(_ ids: [Int], _ audience: Audience) -> Int? {
        guard audience == .executives, let currentOrg else { return nil }
        return ids.first { position(of: $0, in: currentOrg) == .member }
    }

    func edit(_ taskID: Int, _ change: (inout Snapshot) -> Void) -> EditFailure? {
        if failIfRequested() { return EditFailure(Self.nothingChanged) }
        return appendSnapshot(taskID, change) ? nil : EditFailure(Self.nothingChanged)
    }

    func removedByRestricting(_ task: Snapshot) -> [Int] {
        guard let currentOrg else { return [] }
        return task.assignees.filter { position(of: $0, in: currentOrg) == .member }
    }

    func setAudience(_ taskID: Int, _ audience: Audience) -> EditFailure? {
        guard let current = task(taskID)?.current else { return EditFailure(Self.nothingChanged) }
        let removed = audience == .executives ? removedByRestricting(current) : []
        return edit(taskID) {
            $0.audience = audience
            $0.assignees.removeAll { removed.contains($0) }
        }
    }

    func deleteTask(_ id: Int) -> EditFailure? {
        if failIfRequested() { return EditFailure(Self.nothingChanged) }
        tasks.removeAll { $0.id == id }
        return nil
    }

    func meetingTitle(_ id: Int?) -> String? {
        guard let id, let meeting = meetings.first(where: { $0.id == id }), meeting.orgID == currentOrgID, canSee(meeting.audience) else { return nil }
        return meeting.title
    }

    // MARK: Meetings

    func listedMeetings() -> [Meeting] {
        meetings.filter { $0.orgID == currentOrgID && canSee($0.audience) }.sorted { $0.time > $1.time }
    }

    func meeting(_ id: Int) -> Meeting? { listedMeetings().first { $0.id == id } }

    func linkedTasks(_ meetingID: Int) -> [OrgTask] {
        tasks.filter { task in
            task.orgID == currentOrgID && canSee(task.current.audience) && task.history.contains { $0.meetingID == meetingID }
        }
    }

    var myProblemMeetingCount: Int {
        listedMeetings().filter { $0.phase == .problem && $0.registeredBy == currentUserID }.count
    }

    func visibilityPreview(_ meetingID: Int, _ audience: Audience) -> [(task: OrgTask, removed: [Int])] {
        linkedTasks(meetingID)
            .filter { $0.current.audience != audience }
            .map { (task: $0, removed: audience == .executives ? removedByRestricting($0.current) : []) }
    }

    func setMeetingAudience(_ meetingID: Int, _ audience: Audience, applyToLinkedTasks: Bool) -> EditFailure? {
        if failIfRequested() { return EditFailure(Self.nothingChanged) }
        guard let index = meetings.firstIndex(where: { $0.id == meetingID }) else { return EditFailure(Self.nothingChanged) }
        if applyToLinkedTasks {
            for (task, removed) in visibilityPreview(meetingID, audience) {
                appendSnapshot(task.id) {
                    $0.audience = audience
                    $0.assignees.removeAll { removed.contains($0) }
                }
            }
        }
        meetings[index].audience = audience
        return nil
    }

    func deleteMeeting(_ id: Int) -> EditFailure? {
        if failIfRequested() { return EditFailure(Self.nothingChanged) }
        meetings.removeAll { $0.id == id }
        return nil
    }

    // MARK: Organization

    func removeAssignments(of userID: Int, onlyExecutiveTasks: Bool) {
        let affected = tasks.filter {
            $0.orgID == currentOrgID && $0.current.assignees.contains(userID) && (!onlyExecutiveTasks || $0.current.audience == .executives)
        }
        for task in affected {
            appendSnapshot(task.id) { $0.assignees.removeAll { $0 == userID } }
        }
    }

    func roleChangePreview(_ memberID: Int, to position: Position) -> [OrgTask] {
        position == .member
            ? tasks.filter { $0.orgID == currentOrgID && $0.current.audience == .executives && $0.current.assignees.contains(memberID) }
            : []
    }

    private func updateCurrentOrg(_ change: (inout Organization) -> Void) {
        guard let index = organizations.firstIndex(where: { $0.id == currentOrgID }) else { return }
        change(&organizations[index])
    }

    func changeRole(_ memberID: Int, to position: Position) -> EditFailure? {
        if failIfRequested() { return EditFailure(Self.nothingChanged) }
        if position == .member { removeAssignments(of: memberID, onlyExecutiveTasks: true) }
        updateCurrentOrg {
            if position == .member {
                $0.executives.remove(memberID)
                $0.members.insert(memberID)
            } else {
                $0.members.remove(memberID)
                $0.executives.insert(memberID)
            }
        }
        return nil
    }

    func transferLeadership(to userID: Int) -> EditFailure? {
        if failIfRequested() { return EditFailure(Self.nothingChanged) }
        updateCurrentOrg {
            $0.members.remove(userID)
            $0.executives.insert(userID)
            $0.leaderID = userID
        }
        return nil
    }

    func removeMember(_ userID: Int) -> EditFailure? {
        if failIfRequested() { return EditFailure(Self.nothingChanged) }
        removeAssignments(of: userID, onlyExecutiveTasks: false)
        updateCurrentOrg { $0.members.remove(userID) }
        return nil
    }

    func leaveCurrentOrg() -> EditFailure? {
        guard let currentUserID else { return EditFailure(Self.nothingChanged) }
        if failIfRequested() { return EditFailure(Self.nothingChanged) }
        removeAssignments(of: currentUserID, onlyExecutiveTasks: false)
        updateCurrentOrg {
            $0.members.remove(currentUserID)
            $0.executives.remove(currentUserID)
        }
        currentOrgID = memberships.first?.org.id
        return nil
    }

    func deleteCurrentOrg() -> EditFailure? {
        if failIfRequested() { return EditFailure(Self.nothingChanged) }
        let id = currentOrgID
        organizations.removeAll { $0.id == id }
        meetings.removeAll { $0.orgID == id }
        tasks.removeAll { $0.orgID == id }
        currentOrgID = memberships.first?.org.id
        return nil
    }

    func searchOrganizations(_ query: String) -> (found: Bool, organizations: [Organization]) {
        let normalized = query.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        if let exact = organizations.first(where: { $0.name == normalized }) { return (true, [exact]) }
        return (false, organizations.sorted { $0.name < $1.name })
    }

    func join(_ orgID: Int) -> EditFailure? {
        guard let currentUserID, let index = organizations.firstIndex(where: { $0.id == orgID }) else { return EditFailure("Organization does not exist") }
        if organizations[index].everyone.contains(currentUserID) { return EditFailure("Already a member of this organization") }
        organizations[index].members.insert(currentUserID)
        currentOrgID = orgID
        return nil
    }

    func registerOrganization(_ name: String) -> EditFailure? {
        let normalized = name.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        guard let currentUserID else { return EditFailure(Self.nothingChanged) }
        if organizations.contains(where: { $0.name == normalized }) { return EditFailure("That name is already taken. Try another.") }
        let id = newID()
        organizations.append(Organization(id: id, name: normalized, leaderID: currentUserID, executives: [currentUserID], members: []))
        currentOrgID = id
        return nil
    }

    // MARK: Account

    func deleteAccount() -> EditFailure? {
        guard let currentUserID else { return EditFailure(Self.nothingChanged) }
        if isAnswering { return EditFailure("Wait for your current answer to finish, then try again.") }
        if organizations.contains(where: { $0.leaderID == currentUserID }) {
            return EditFailure("Transfer leadership of every organization you lead before deleting your account.")
        }
        for org in organizations where org.everyone.contains(currentUserID) {
            currentOrgID = org.id
            removeAssignments(of: currentUserID, onlyExecutiveTasks: false)
            updateCurrentOrg {
                $0.members.remove(currentUserID)
                $0.executives.remove(currentUserID)
            }
        }
        people.removeAll { $0.id == currentUserID }
        signOut()
        return nil
    }

    // MARK: Ask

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
        let fails = nextAnswerFails
        nextAnswerFails = false
        // Placeholder for the POST /chat event stream.
        let words = "This is a sample answer. The app isn't connected to the chat API yet.".split(separator: " ")
        for (offset, word) in words.enumerated() {
            try? await Task.sleep(for: .milliseconds(90))
            chat[index].text += (chat[index].text.isEmpty ? "" : " ") + word
            if fails && offset == 3 {
                chat[index].failed = true
                return
            }
        }
    }
}

struct EditFailure: Error, Identifiable {
    let id = UUID()
    let detail: String
    init(_ detail: String) { self.detail = detail }
}
