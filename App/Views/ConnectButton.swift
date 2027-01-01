import SwiftUI

/// 大圆形连接按钮（同类 VPN 产品的标准布局），液态玻璃外环。
struct ConnectButton: View {
    @Environment(VPNManager.self) private var vpn

    private var isActive: Bool {
        vpn.state == .connected || vpn.state == .connecting
    }

    var body: some View {
        Button {
            toggle()
        } label: {
            ZStack {
                Circle()
                    .fill(Mono.glass)
                    .background(.ultraThinMaterial, in: Circle())
                    .overlay(Circle().stroke(Mono.stroke, lineWidth: 0.5))
                    .frame(width: 190, height: 190)

                Circle()
                    .fill(isActive ? Mono.accent : Color(white: 0.14))
                    .frame(width: 150, height: 150)
                    .shadow(color: isActive ? Color.white.opacity(0.35) : .clear, radius: 24)

                Image(systemName: "power")
                    .font(.system(size: 56, weight: .light))
                    .foregroundStyle(isActive ? Mono.background : Mono.primary)
            }
        }
        .buttonStyle(.plain)
        .animation(.spring(response: 0.35, dampingFraction: 0.7), value: isActive)
    }

    private func toggle() {
        switch vpn.state {
        case .disconnected, .error:
            Task { await vpn.connect() }
        case .connected, .connecting:
            vpn.disconnect()
        case .disconnecting:
            break
        }
    }
}
