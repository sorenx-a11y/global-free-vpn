import SwiftUI

/// 区域选择列表。
struct ServerListView: View {
    @Environment(VPNManager.self) private var vpn

    var body: some View {
        VStack(spacing: 12) {
            ForEach(Constants.regions) { region in
                Button {
                    Task { await vpn.switchRegion(to: region) }
                } label: {
                    HStack {
                        Text(region.displayName)
                            .font(.body.weight(.medium))
                            .foregroundStyle(Mono.primary)

                        Spacer()

                        if region.id == vpn.selectedRegion.id {
                            Image(systemName: "checkmark.circle.fill")
                                .foregroundStyle(Mono.accent)
                        }
                    }
                    .padding(.horizontal, 20)
                    .padding(.vertical, 18)
                    .glassCard(cornerRadius: 18)
                }
                .buttonStyle(.plain)
            }
        }
    }
}
