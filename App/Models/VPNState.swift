import Foundation

/// VPN 连接状态机。
enum VPNState: Equatable {
    case disconnected
    case connecting
    case connected
    case disconnecting
    case error(String)

    var label: String {
        switch self {
        case .disconnected: return "Disconnected"
        case .connecting: return "Connecting…"
        case .connected: return "Connected"
        case .disconnecting: return "Disconnecting…"
        case .error(let message): return message
        }
    }
}
