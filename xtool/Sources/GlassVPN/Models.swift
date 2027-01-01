import Foundation

/// 一个服务器区域（对应原「de / hk」切换）。
struct ServerRegion: Identifiable, Hashable {
    let id: String
    let name: String
    let flag: String
    var host: String

    // 内嵌免费节点（完整 WireGuard 配置）；原运营商渠道这些字段为空。
    var port: Int? = nil
    var staticPrivateKey: String? = nil
    var staticPublicKey: String? = nil
    var staticPresharedKey: String? = nil
    var staticAddress: String? = nil
    var staticMTU: Int? = nil
    var speedText: String? = nil

    var displayName: String { "\(flag)  \(name)" }
    var isFreeNode: Bool { staticPrivateKey != nil }
    var endpointText: String {
        if let port { return "\(host):\(port)" }
        return host
    }
    var staticConfig: WireGuardConfig? {
        guard let pk = staticPrivateKey,
              let pub = staticPublicKey,
              let address = staticAddress,
              let port else { return nil }
        return WireGuardConfig(
            privateKey: pk,
            address: address,
            dns: ["1.1.1.1"],
            mtu: staticMTU ?? 1280,
            publicKey: pub,
            endpoint: "\(host):\(port)",
            allowedIPs: ["0.0.0.0/0", "::/0"],
            persistentKeepalive: 25,
            presharedKey: staticPresharedKey
        )
    }
}

/// VPN 连接状态机。
enum VPNState: Equatable {
    case disconnected
    case connecting
    case connected
    case disconnecting
    case failed(String)

    var label: String {
        switch self {
        case .disconnected: return "未连接"
        case .connecting: return "连接中…"
        case .connected: return "已连接"
        case .disconnecting: return "断开中…"
        case .failed(let message): return message
        }
    }
}
