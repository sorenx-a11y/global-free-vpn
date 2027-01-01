import SwiftUI

struct ContentView: View {
    @Environment(VPNManager.self) private var vpn

    var body: some View {
        ZStack {
            Mono.background.ignoresSafeArea()

            // 背景柔和光晕（黑白）
            RadialGradient(
                colors: [Color(white: 0.18), Mono.background],
                center: .top,
                startRadius: 0,
                endRadius: 520
            )
            .ignoresSafeArea()

            VStack(spacing: 28) {
                StatusHeader()

                ConnectButton()

                ServerListView()

                Spacer()
            }
            .padding(.horizontal, 24)
            .padding(.top, 48)
        }
        .tint(Mono.accent)
    }
}

#Preview {
    ContentView()
        .environment(VPNManager())
        .preferredColorScheme(.dark)
}
