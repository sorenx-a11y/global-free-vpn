import SwiftUI

struct RootView: View {
    @EnvironmentObject private var vpn: VPNController
    @State private var showSettings = false

    var body: some View {
        ZStack {
            Mono.background.ignoresSafeArea()

            RadialGradient(
                colors: [Color(white: 0.16), Mono.background],
                center: .top,
                startRadius: 0,
                endRadius: 560
            )
            .ignoresSafeArea()

            VStack(spacing: 0) {
                topBar

                ScrollView {
                    VStack(spacing: 26) {
                        StatusHeader()
                        ConnectButton()
                        RegionSelector()
                        if vpn.currentConfig != nil || vpn.hasManualConfig {
                            configSummary
                        }
                    }
                    .padding(.horizontal, 22)
                    .padding(.top, 8)
                    .padding(.bottom, 44)
                }
                .scrollEdgeEffectStyle(.soft, for: .top)
            }
        }
        .sheet(isPresented: $showSettings) {
            SettingsView()
                .environmentObject(vpn)
        }
        .preferredColorScheme(.dark)
    }

    private var topBar: some View {
        HStack {
            VStack(alignment: .leading, spacing: 2) {
                Text("Global Free VPN")
                    .font(.headline.weight(.semibold))
                    .foregroundStyle(Mono.primary)
                Text("WireGuard")
                    .font(.caption2)
                    .foregroundStyle(Mono.secondary)
            }

            Spacer()

            Button {
                showSettings = true
            } label: {
                Image(systemName: "gearshape")
                    .font(.system(size: 17, weight: .medium))
                    .foregroundStyle(Mono.primary)
                    .frame(width: 42, height: 42)
            }
            .glassEffect(.regular.interactive(), in: Circle())
        }
        .padding(.horizontal, 22)
        .padding(.top, 10)
        .padding(.bottom, 6)
    }

    private var configSummary: some View {
        VStack(alignment: .leading, spacing: 8) {
            if let config = vpn.currentConfig {
                row("服务器", config.endpointHost.isEmpty ? config.endpoint : config.endpointHost)
                row("地址", config.address)
                row("公钥", String(config.publicKey.prefix(24)) + "…")
            } else if vpn.hasManualConfig {
                Text("已导入手动配置，点击连接生效")
                    .font(.footnote)
                    .foregroundStyle(Mono.secondary)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 16)
        .padding(.vertical, 14)
        .glassCard(radius: 18)
    }

    private func row(_ title: String, _ value: String) -> some View {
        HStack {
            Text(title)
                .font(.caption)
                .foregroundStyle(Mono.secondary)
            Spacer()
            Text(value)
                .font(.caption.monospaced())
                .foregroundStyle(Mono.primary)
                .lineLimit(1)
        }
    }
}
