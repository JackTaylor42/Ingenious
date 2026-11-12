import SwiftUI

/// REQUIRES: Nothing.
/// MODIFIES: Nothing.
/// EFFECTS: Defines the app's named colors (text, icon, surface, control and border) from fixed hex values.
extension Color {
    /// REQUIRES: hex holds a 24-bit color in 0xRRGGBB form.
    /// MODIFIES: Nothing.
    /// EFFECTS: Creates an opaque color from the red, green and blue bytes of hex.
    private init(hex: UInt32) {
        self.init(
            red: Double(hex >> 16 & 0xFF) / 255,
            green: Double(hex >> 8 & 0xFF) / 255,
            blue: Double(hex & 0xFF) / 255
        )
    }

    static let textPrimary = Color(hex: 0x17172B)
    static let textSecondary = Color(hex: 0x5C5C70)
    static let textAccent = Color(hex: 0x4338CA)
    static let textTag = Color(hex: 0x312A9E)
    static let textDanger = Color(hex: 0xD70015)
    static let iconChevron = Color(hex: 0x8A8A9A)
    static let surfaceGrouped = Color(hex: 0xF3F3F9)
    static let surfaceTag = Color(hex: 0xE6E5F7)
    static let controlTrack = Color(hex: 0xE3E3EC)
    static let borderSeparator = Color(hex: 0xD3D3DE)
}

/// REQUIRES: The Figtree font file is bundled with the app.
/// MODIFIES: Nothing.
/// EFFECTS: Defines the app's named text styles as Figtree faces at fixed sizes that scale with Dynamic Type.
extension Font {
    /// REQUIRES: face is a Figtree PostScript weight name, such as "Bold" or "Regular".
    /// MODIFIES: Nothing.
    /// EFFECTS: Returns the font "Figtree-<face>" at size points, scaled relative to the given text style.
    // Figtree ships as one variable font, and each weight is reachable by its own PostScript name.
    private static func figtree(_ size: CGFloat, _ face: String, _ style: Font.TextStyle) -> Font {
        .custom("Figtree-\(face)", size: size, relativeTo: style)
    }

    static let titleLarge = figtree(34, "Bold", .largeTitle)
    static let titleMedium = figtree(24, "Bold", .title2)
    static let titleSmall = figtree(22, "Bold", .title3)
    static let emphasisCreated = figtree(20, "Bold", .title3)
    static let bodyStrong = figtree(17, "SemiBold", .body)
    static let bodyRegular = figtree(17, "Regular", .body)
    static let metaStrong = figtree(15, "SemiBold", .subheadline)
    static let metaMedium = figtree(15, "Medium", .subheadline)
    static let metaRegular = figtree(15, "Regular", .subheadline)
    static let labelSection = figtree(13, "SemiBold", .footnote)
    static let caption = figtree(13, "Regular", .footnote)
}
