import SwiftUI

/// 顶部状态：当前区域 + 状态文字 + 延迟。
struct StatusHeader: View {
    @Environment(VPNManager.self) private var vpn

    var body: some View {
        VStack(spacing: 6) {
            Text(vpn.selectedRegion.displayName)
                .font(.title2.weight(.semibold))
                .foregroundStyle(Mono.primary)

            HStack(spacing: 8) {
                Circle()
                    .fill(statusColor)
                    .frame(width: 8, height: 8)

                Text(vpn.state.label)
                    .font(.subheadline)
                    .foregroundStyle(Mono.secondary)

                if let latency = vpn.latency {
                    Text("·  \(latency) ms")
                        .font(.subheadline.monospacedDigit())
                        .foregroundStyle(Mono.secondary)
                }
            }
        }
        .padding(.vertical, 8)
    }

    private var statusColor: Color {
        switch vpn.state {
        case .connected: return Mono.accent
        case .connecting, .disconnecting: return Mono.accentDim
        case .disconnected: return Mono.secondary
        case .error: return Mono.accentDim
        }
    }
}
