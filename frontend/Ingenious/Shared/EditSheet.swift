import SwiftUI

/// REQUIRES: Shown in a sheet. submit returns true when it succeeded and false when it failed.
/// MODIFIES: Its own @State isSubmitting; whatever submit changes. Dismisses the sheet on Cancel and when
/// submit returns true.
/// EFFECTS: Shows a form with failure, if any, above content, plus Cancel and a confirm button titled action.
/// The confirm button is disabled while canSubmit is false or a submit is running.
// A sheet with Cancel, a title and one confirming action, matching every edit screen.
struct EditSheet<Content: View>: View {
    @Environment(\.dismiss) private var dismiss
    let title: String
    var action = "Save"
    let canSubmit: Bool
    let failure: String?
    let submit: () async -> Bool
    @ViewBuilder var content: Content
    @State private var isSubmitting = false

    var body: some View {
        NavigationStack {
            Form {
                if let failure { FailureLine(detail: failure) }
                content
            }
            .navigationTitle(title)
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Cancel") { dismiss() } }
                ToolbarItem(placement: .confirmationAction) {
                    Button(action) {
                        isSubmitting = true
                        Task {
                            if await submit() { dismiss() }
                            isSubmitting = false
                        }
                    }
                    .disabled(!canSubmit || isSubmitting)
                }
            }
        }
    }
}
