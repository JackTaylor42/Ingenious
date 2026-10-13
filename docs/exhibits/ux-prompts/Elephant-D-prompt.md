# Elephant D prompt (generates Exhibit E-DA)

*Role.* You are the Lead UI/UX Architect designing a mobile app UI.

*Inputs.* (1) The Project Proposal slide deck (PDF text). (2) The StoryMap (image) and its sixteen feature cards with acceptance criteria. (3) Look-and-feel preference: **neutral system look**, platform default colors and typography, one accent color, high contrast, light mode first. (4) Platform: **iOS, Apple Human Interface Guidelines**.

*Task.* Design the mobile app's UI/UX as a **plaintext markdown UX interactions specification**. Mermaid wireframes are allowed for the main UI elements and flows. No full-fidelity screens and no code.

*Rules.*
- Each screen has a **Goal** and a **Rationale** tied to the StoryMap and the Proposal.
- Each flow between screens is justified by the StoryMap's UX flow.
- Build deep context and debate the architecture and product logic before any visuals.
- The goal is a native prototype that tests the value proposition, not a release. Exclude enterprise security, scalability and reliability hardening.
- Exclude standard supporting flows: account setup, login, bug reporting, reviews and feedback, third-party payment, subscriptions.
- If the app needs sign-in to deliver its value, include a trial/demo flow with a signed-in demo user.
- iOS follows Apple HIG.
- Plain English with minimal jargon.

*Output.* Exhibit E-DA, saved with this prompt.
