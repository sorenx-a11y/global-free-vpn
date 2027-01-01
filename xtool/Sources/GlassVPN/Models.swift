import Foundation

/// 一个服务器区域（对应原「de / hk」切换）。
struct ServerRegion: Identifiable, Hashable {
    let id: String
    let name: String
    let flag: String
    var host: String

    var displayName: String { "\(flag)  \(name)" }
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
