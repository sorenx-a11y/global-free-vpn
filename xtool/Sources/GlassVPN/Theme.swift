import SwiftUI

/// 纯黑白配色。液态玻璃在黑白之上叠加半透明与高光。
enum Mono {
    static let background = Color(white: 0.015)
    static let primary = Color(white: 0.96)
    static let secondary = Color(white: 0.62)
    static let stroke = Color(white: 1.0, opacity: 0.16)
    static let accent = Color.white
    static let accentDim = Color(white: 0.72)
}

/// 液态玻璃卡片（iOS 26 `glassEffect`）。
struct GlassCardModifier: ViewModifier {
    var radius: CGFloat = 24

    func body(content: Content) -> some View {
        content
            .glassEffect(.regular, in: RoundedRectangle(cornerRadius: radius, style: .continuous))
            .overlay(
                RoundedRectangle(cornerRadius: radius, style: .continuous)
                    .strokeBorder(Mono.stroke, lineWidth: 0.5)
            )
    }
}

extension View {
    func glassCard(radius: CGFloat = 24) -> some View {
        modifier(GlassCardModifier(radius: radius))
    }
}
