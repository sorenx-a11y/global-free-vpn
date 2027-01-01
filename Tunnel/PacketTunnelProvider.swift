import Foundation
import NetworkExtension
import os
import WireGuardKit

/// WireGuard 网络扩展隧道。接入 `WireGuardKit`（wireguard-apple）后即可编译。
class PacketTunnelProvider: NEPacketTunnelProvider {
    private let log = Logger(subsystem: "com.glassvpn.app.tunnel", category: "Tunnel")

    private lazy var adapter: WireGuardAdapter = {
        WireGuardAdapter(with: self) { [weak self] level, message in
            self?.log.log(level: level.osLogLevel, "\(message, privacy: .public)")
        }
    }()

    override func startTunnel(options: [String: NSObject]?, completionHandler: @escaping (Error?) -> Void) {
        guard let raw = protocolConfiguration.providerConfiguration?[Constants.tunnelConfigKey] as? String,
              let wg = try? WireGuardConfig(conf: raw),
              let tunnelConfig = Self.makeTunnelConfiguration(from: wg) else {
            log.error("无效的 WireGuard 配置")
            completionHandler(ConfigError.missingFields)
            return
        }

        adapter.start(tunnelConfiguration: tunnelConfig) { error in
            completionHandler(error)
        }
    }

    override func stopTunnel(with reason: NEProviderStopReason, completionHandler: @escaping () -> Void) {
        adapter.stop { _ in
            completionHandler()
        }
    }

    override func handleAppMessage(_ messageData: Data, completionHandler: ((Data?) -> Void)?) {
        // 预留：可用于运行时更新配置 / 查询状态
        completionHandler?(nil)
    }

    // MARK: - 配置转换

    static func makeTunnelConfiguration(from wg: WireGuardConfig) -> TunnelConfiguration? {
        guard let privateKey = PrivateKey(base64Key: wg.privateKey),
              let publicKey = PublicKey(base64Key: wg.publicKey) else {
            return nil
        }

        let addresses = wg.address.split(separator: ",").compactMap { IPAddressRange(String($0)) }
        guard !addresses.isEmpty else { return nil }

        let dns = wg.dns.compactMap { DNSServer(from: String($0)) }
        let allowedIPs = wg.allowedIPs.compactMap { IPAddressRange($0) }
        guard !allowedIPs.isEmpty else { return nil }

        let endpoint = Endpoint(from: wg.endpoint)

        let interface = InterfaceConfiguration(
            privateKey: privateKey,
            addresses: addresses,
            listenPort: nil,
            mtu: UInt16(wg.mtu),
            dns: dns,
            dnsSearch: []
        )

        let peer = PeerConfiguration(
            publicKey: publicKey,
            preSharedKey: nil,
            allowedIPs: allowedIPs,
            endpoint: endpoint,
            persistentKeepAlive: UInt16(wg.persistentKeepalive)
        )

        return TunnelConfiguration(name: "glass", interface: interface, peers: [peer])
    }
}

private extension WireGuardLogLevel {
    var osLogLevel: OSLogType {
        switch self {
        case .verbose: return .debug
        case .debug: return .debug
        case .info: return .info
        case .warning: return .default
        case .error: return .error
        }
    }
}
