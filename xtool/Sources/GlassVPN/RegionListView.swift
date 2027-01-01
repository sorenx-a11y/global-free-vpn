import SwiftUI

/// 收起状态的地区选择器：一行显示当前地区和国旗，点一下弹出选择列表。
struct RegionSelector: View {
    @EnvironmentObject private var vpn: VPNController
    @State private var showPicker = false

    var body: some View {
        Button {
            showPicker = true
        } label: {
            HStack(spacing: 14) {
                Text(vpn.selectedRegion.flag)
                    .font(.title3)

                VStack(alignment: .leading, spacing: 2) {
                    Text(vpn.selectedRegion.name)
                        .font(.body.weight(.medium))
                        .foregroundStyle(Mono.primary)
                    Text(subtitle)
                        .font(.caption)
                        .foregroundStyle(Mono.secondary)
                        .lineLimit(1)
                }

                Spacer()

                Image(systemName: "chevron.down")
                    .font(.footnote.weight(.semibold))
                    .foregroundStyle(Mono.secondary)
            }
            .padding(.horizontal, 18)
            .padding(.vertical, 14)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .glassCard(radius: 18)
        .sheet(isPresented: $showPicker) {
            RegionPickerSheet()
                .environmentObject(vpn)
                .presentationDetents([.medium, .large])
        }
    }

    private var subtitle: String {
        if let speed = vpn.selectedRegion.speedText {
            return "免费节点 · \(speed) · 点击切换"
        }
        return "点击切换地区"
    }
}

/// 弹出的地区选择列表。
struct RegionPickerSheet: View {
    @EnvironmentObject private var vpn: VPNController
    @Environment(\.dismiss) private var dismiss

    private var operatorRegions: [ServerRegion] {
        vpn.regions.filter { !$0.isFreeNode }
    }
    private var freeRegions: [ServerRegion] {
        vpn.regions.filter { $0.isFreeNode }
    }

    var body: some View {
        NavigationStack {
            ZStack {
                Mono.background.ignoresSafeArea()

                ScrollView {
                    VStack(alignment: .leading, spacing: 12) {
                        if !operatorRegions.isEmpty {
                            sectionTitle("原加速渠道")
                            ForEach(operatorRegions) { region in
                                row(region)
                            }
                        }
                        if !freeRegions.isEmpty {
                            sectionTitle("免费节点（已测速）")
                            ForEach(freeRegions) { region in
                                row(region)
                            }
                        }
                    }
                    .padding(20)
                }
                .scrollEdgeEffectStyle(.soft, for: .top)
            }
            .navigationTitle("选择地区")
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

    private func sectionTitle(_ text: String) -> some View {
        Text(text)
            .font(.footnote.weight(.semibold))
            .foregroundStyle(Mono.secondary)
            .padding(.top, 4)
    }

    private func row(_ region: ServerRegion) -> some View {
        Button {
            vpn.switchRegion(to: region.id)
            dismiss()
        } label: {
            HStack(spacing: 14) {
                Text(region.flag)
                    .font(.title3)

                VStack(alignment: .leading, spacing: 2) {
                    Text(region.name)
                        .font(.body.weight(.medium))
                        .foregroundStyle(Mono.primary)
                    Text(subtitle(for: region))
                        .font(.caption.monospaced())
                        .foregroundStyle(Mono.secondary)
                        .lineLimit(1)
                }

                Spacer()

                if region.id == vpn.selectedRegionID {
                    Image(systemName: "checkmark.circle.fill")
                        .foregroundStyle(Mono.accent)
                }
            }
            .padding(.horizontal, 18)
            .padding(.vertical, 14)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .glassCard(radius: 18)
    }

    private func subtitle(for region: ServerRegion) -> String {
        if let speed = region.speedText {
            return "\(region.endpointText) · \(speed)"
        }
        return region.host
    }
}
