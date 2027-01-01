import SwiftUI

/// 大圆形连接按钮（同类 VPN 产品的标准布局），液态玻璃。
struct ConnectButton: View {
    @EnvironmentObject private var vpn: VPNController
    @State private var spin = false

    private var isOn: Bool {
        vpn.state == .connected || vpn.state == .connecting
    }
    private var isBusy: Bool {
        vpn.state == .connecting || vpn.state == .disconnecting
    }

    var body: some View {
        ZStack {
            if isBusy {
                Circle()
                    .trim(from: 0, to: 0.72)
                    .stroke(Color.white, style: StrokeStyle(lineWidth: 3, lineCap: .round))
                    .frame(width: 236, height: 236)
                    .rotationEffect(.degrees(spin ? 360 : 0))
                    .animation(.linear(duration: 0.9).repeatForever(autoreverses: false), value: spin)
            }

            Button {
                vpn.toggle()
            } label: {
                ZStack {
                    Circle()
                        .strokeBorder(Mono.stroke, lineWidth: 0.6)

                    Image(systemName: "power")
                        .font(.system(size: 60, weight: .light))
                        .foregroundStyle(isOn ? Color.black : Mono.primary)
                }
                .frame(width: 210, height: 210)
                .glassEffect(
                    isOn
                        ? .regular.tint(Color.white.opacity(0.86)).interactive()
                        : .regular.interactive(),
                    in: Circle()
                )
            }
            .buttonStyle(.plain)
            .disabled(isBusy)
        }
        .frame(width: 240, height: 240)
        .onAppear { spin = true }
    }
}
