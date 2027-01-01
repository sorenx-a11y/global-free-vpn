import SwiftUI

struct SettingsView: View {
    @EnvironmentObject private var vpn: VPNController
    @Environment(\.dismiss) private var dismiss
    @State private var importMessage: String?

    var body: some View {
        NavigationStack {
            ZStack {
                Mono.background.ignoresSafeArea()

                ScrollView {
                    VStack(spacing: 20) {
                        serverSection
                        manualConfigSection
                        aboutSection
                    }
                    .padding(20)
                }
                .scrollEdgeEffectStyle(.soft, for: .top)
            }
            .navigationTitle("设置")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("完成") { dismiss() }
                        .foregroundStyle(Mono.accent)
                }
            }
        }
        .preferredColorScheme(.dark)
    }

    // MARK: - 服务器

    private var serverSection: some View {
        VStack(alignment: .leading, spacing: 14) {
            sectionTitle("服务器")

            ForEach(vpn.regions.filter { !$0.isFreeNode }) { region in
                VStack(alignment: .leading, spacing: 6) {
                    Text(region.displayName)
                        .font(.footnote.weight(.semibold))
                        .foregroundStyle(Mono.primary)
                    TextField("服务器地址（IP 或域名）", text: hostBinding(region.id))
                        .textInputAutocapitalization(.never)
                        .autocorrectionDisabled()
                        .font(.body.monospaced())
                        .foregroundStyle(Mono.primary)
                }
            }
        }
        .padding(16)
        .glassCard(radius: 20)
    }

    // MARK: - 手动配置

    private var manualConfigSection: some View {
        VStack(alignment: .leading, spacing: 12) {
            sectionTitle("手动配置（可选）")

            Text("粘贴一份 WireGuard .conf，导入后点连接即可使用，无需后端服务器。")
                .font(.caption)
                .foregroundStyle(Mono.secondary)

            TextEditor(text: $vpn.manualConfigText)
                .font(.caption.monospaced())
                .autocorrectionDisabled()
                .textInputAutocapitalization(.never)
                .scrollContentBackground(.hidden)
                .padding(8)
                .frame(minHeight: 120)
                .background(
                    Color.white.opacity(0.05),
                    in: RoundedRectangle(cornerRadius: 12, style: .continuous)
                )
                .overlay(
                    RoundedRectangle(cornerRadius: 12, style: .continuous)
                        .strokeBorder(Mono.stroke, lineWidth: 0.5)
                )

            HStack {
                Button {
                    let ok = vpn.importManualConfig()
                    importMessage = ok ? "已导入" : "导入失败：格式无效"
                } label: {
                    Label("导入", systemImage: "arrow.down.doc")
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 8)
                }
                .buttonStyle(.glass)
                .controlSize(.large)

                Button {
                    vpn.clearManualConfig()
                    importMessage = nil
                } label: {
                    Label("清除", systemImage: "trash")
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 8)
                }
                .buttonStyle(.glass)
                .controlSize(.large)
            }

            if let message = importMessage {
                Text(message)
                    .font(.footnote)
                    .foregroundStyle(Mono.primary)
            }
        }
        .padding(16)
        .glassCard(radius: 20)
    }

    private var aboutSection: some View {
        VStack(alignment: .leading, spacing: 8) {
            sectionTitle("关于")
            Text("Global Free VPN · 液态玻璃 / 黑白")
                .font(.footnote)
                .foregroundStyle(Mono.secondary)
            Text("WireGuard 客户端 · v1.0")
                .font(.footnote)
                .foregroundStyle(Mono.secondary)
        }
        .padding(16)
        .frame(maxWidth: .infinity, alignment: .leading)
        .glassCard(radius: 20)
    }

    // MARK: - 辅助

    private func sectionTitle(_ text: String) -> some View {
        Text(text)
            .font(.headline)
            .foregroundStyle(Mono.primary)
    }

    private func hostBinding(_ regionID: String) -> Binding<String> {
        Binding(
            get: { vpn.regions.first(where: { $0.id == regionID })?.host ?? "" },
            set: { vpn.setHost($0, for: regionID) }
        )
    }
}
