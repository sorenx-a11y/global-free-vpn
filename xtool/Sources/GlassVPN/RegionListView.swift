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
                    Text("点击切换地区")
                        .font(.caption)
                        .foregroundStyle(Mono.secondary)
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
}

/// 弹出的地区选择列表。
struct RegionPickerSheet: View {
    @EnvironmentObject private var vpn: VPNController
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            ZStack {
                Mono.background.ignoresSafeArea()

                ScrollView {
                    VStack(spacing: 12) {
                        ForEach(vpn.regions) { region in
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
                                        Text(region.host)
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
}
