import Foundation
import NetworkExtension
import os
import WireGuardKit

/// WireGuard 网络扩展隧道：接收主 App 传入的 .conf，交给 WireGuardAdapter 建隧道。
class PacketTunnelProvider: NEPacketTunnelProvider {
    private let log = Logger(subsystem: "com.glassvpn.app.tunnel", category: "Tunnel")

    private lazy var adapter: WireGuardAdapter = {
        WireGuardAdapter(with: self, logHandler: { [weak self] level, message in
            let logLevel: OSLogType = level == .error ? .error : .debug
            self?.log.log(level: logLevel, "\(message, privacy: .public)")
        })
    }()

    override func startTunnel(options: [String: NSObject]?, completionHandler: @escaping (Error?) -> Void) {
        guard let raw = protocolConfiguration.providerConfiguration?["wireguardConfig"] as? String,
              let wg = try? WireGuardConfig(conf: raw),
              let tunnelConfig = Self.makeTunnelConfiguration(from: wg) else {
            completionHandler(ConfigError.missingFields)
            return
        }

        adapter.start(tunnelConfiguration: tunnelConfig) { [weak self] error in
            if let error {
                self?.log.error("WireGuard start failed: \(error.localizedDescription, privacy: .public)")
            }
            completionHandler(error)
        }
    }

    override func stopTunnel(with reason: NEProviderStopReason, completionHandler: @escaping () -> Void) {
        adapter.stop { _ in
            completionHandler()
        }
    }

    override func handleAppMessage(_ messageData: Data, completionHandler: ((Data?) -> Void)?) {
        completionHandler?(nil)
    }

    static func makeTunnelConfiguration(from wg: WireGuardConfig) -> TunnelConfiguration? {
        guard let privateKey = PrivateKey(base64Key: wg.privateKey),
              let publicKey = PublicKey(base64Key: wg.publicKey) else {
            return nil
        }

        let addresses = wg.address.split(separator: ",").compactMap {
            IPAddressRange(from: String($0).trimmingCharacters(in: .whitespaces))
        }
        guard !addresses.isEmpty else { return nil }

        let dns = wg.dns.compactMap { DNSServer(from: String($0)) }
        let allowedIPs = wg.allowedIPs.compactMap {
            IPAddressRange(from: $0.trimmingCharacters(in: .whitespaces))
        }
        guard !allowedIPs.isEmpty else { return nil }

        var interface = InterfaceConfiguration(privateKey: privateKey)
        interface.addresses = addresses
        interface.listenPort = nil
        interface.mtu = UInt16(wg.mtu)
        interface.dns = dns
        interface.dnsSearch = []

        var peer = PeerConfiguration(publicKey: publicKey)
        if let psk = wg.presharedKey, !psk.isEmpty {
            peer.preSharedKey = PreSharedKey(base64Key: psk)
        }
        peer.allowedIPs = allowedIPs
        peer.endpoint = Endpoint(from: wg.endpoint)
        peer.persistentKeepAlive = UInt16(wg.persistentKeepalive)

        return TunnelConfiguration(name: "Global Free VPN", interface: interface, peers: [peer])
    }
}
