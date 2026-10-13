# Elephant D prompt for Part B (generates Exhibit E-DB)

*Context.* A new context. The only input is the final Exhibit E-DA (the UX interactions specification for the iOS app "Ingenious Meetings").

*Role.* You are the Lead UI/UX Architect. Turn the specification into minimal mockups for human usability testing.

*Task.* Generate the app's screens as **SVG files** that can be imported into a design tool such as Figma.

*Rules.*
- Screens are minimal and functional, suitable for usability testing with humans. No full-fidelity visuals, no illustrations, no code beyond the SVG markup itself.
- Mock up **every screen** in E-DA, and for each one every state that a task could land on (for example empty, working, answered, error, executive view and member view where they differ). Show every button, field, row, tab, banner and sheet that E-DA says is on the screen, with the wording E-DA gives.
- Each file is one iPhone portrait screen, 390 by 844 points, with the iOS status bar, navigation bar, tab bar and sheet shapes the specification describes. Use only system-style grays, system blue as the one accent, and the status colors in E-DA rule 14.
- Each screen must stand alone: no arrows, no "next screen" hints, no annotations on the artwork.
- Follow Apple Human Interface Guidelines: 44-point minimum touch targets, a large title in list tabs, sheets with Cancel at top left and the confirming action at top right.
- Name files `SCR-NN-state.svg` and write an index of every file with the screen id, the state, and the E-DA section it comes from.

*Output.* Exhibit E-DB: the SVG files and the index.
