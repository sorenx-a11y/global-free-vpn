import SwiftUI

/// 纯黑白配色。液态玻璃在黑白之上叠加半透明与高光。
enum Mono {
    // 背景用近纯黑
    static let background = Color(white: 0.015)
    // 玻璃卡片基底
    static let glass = Color(white: 0.10, opacity: 0.55)
    // 主文字近纯白
    static let primary = Color(white: 0.96)
    // 次级文字
    static let secondary = Color(white: 0.62)
    // 玻璃高光描边
    static let stroke = Color(white: 1.0, opacity: 0.18)
    // 强调色仍保持黑白：用纯白做主强调，灰做次级
    static let accent = Color.white
    static let accentDim = Color(white: 0.72)
}

/// 液态玻璃卡片。iOS 26 用原生 `glassEffect`，旧系统降级为 `ultraThinMaterial`。
struct GlassCard: ViewModifier {
    var cornerRadius: CGFloat = 24

    func body(content: Content) -> some View {
        content
            .background {
                if #available(iOS 26.0, *) {
                    RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
                        .fill(.clear)
                        .glassEffect()
                } else {
                    RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
                        .fill(Mono.glass)
                        .background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: cornerRadius, style: .continuous))
                }
            }
            .overlay {
                RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
                    .stroke(Mono.stroke, lineWidth: 0.5)
            }
    }
}

extension View {
    func glassCard(cornerRadius: CGFloat = 24) -> some View {
        modifier(GlassCard(cornerRadius: cornerRadius))
    }
}
