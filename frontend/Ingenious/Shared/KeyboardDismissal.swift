import SwiftUI

/// REQUIRES: Nothing.
/// MODIFIES: Gesture recognizers on app windows, through install.
/// EFFECTS: Delegate of a window-wide tap recognizer that ends editing, so a tap outside a text field
/// closes the keyboard.
// Tapping anywhere outside a text field puts the keyboard away. It sits on the window so it covers every
// screen and sheet, and lets the tap through so buttons and rows still respond.
final class KeyboardDismissal: NSObject, UIGestureRecognizerDelegate {
    static let shared = KeyboardDismissal()

    /// REQUIRES: The app's window scenes are connected, so call it after the first window appears.
    /// MODIFIES: Adds one tap recognizer to each window of each connected scene that does not have one
    /// from this object.
    /// EFFECTS: Each recognizer sends endEditing to its window and does not cancel the touch. Repeat calls
    /// add nothing to windows that already have one.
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

    /// REQUIRES: touch is delivered to the tap recognizer that install added.
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns false when the touched view or an ancestor is a UITextField or UITextView, else true.
    // A tap inside a text field moves the cursor there instead of closing the keyboard.
    func gestureRecognizer(_ gestureRecognizer: UIGestureRecognizer, shouldReceive touch: UITouch) -> Bool {
        !sequence(first: touch.view, next: { $0?.superview }).contains { $0 is UITextField || $0 is UITextView }
    }

    /// REQUIRES: Nothing.
    /// MODIFIES: Nothing.
    /// EFFECTS: Always returns true, so this recognizer runs alongside the recognizers of other views.
    func gestureRecognizer(_ gestureRecognizer: UIGestureRecognizer, shouldRecognizeSimultaneouslyWith other: UIGestureRecognizer) -> Bool {
        true
    }
}
