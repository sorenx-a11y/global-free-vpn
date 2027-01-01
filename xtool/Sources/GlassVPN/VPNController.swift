import Foundation
import Combine
import NetworkExtension

/// VPN 客户端状态机：解析/拉取 WireGuard 配置，并通过 NETunnelProviderManager
/// 启动 PacketTunnel 扩展（com.glassvpn.app.tunnel）。
@MainActor
final class VPNController: ObservableObject {
    @Published var state: VPNState = .disconnected
    @Published var selectedRegionID: String
    @Published var latency: Int?
    @Published var regions: [ServerRegion]
    @Published var currentConfig: WireGuardConfig?
    @Published var manualConfigText: String

    private let defaults = UserDefaults.standard
    private var tunnelManager: NETunnelProviderManager?
    private var statusObserver: NSObjectProtocol?

    private static let providerBundleIdentifier = "com.glassvpn.app.tunnel"
    private static let tunnelConfigKey = "wireguardConfig"

    var selectedRegion: ServerRegion {
        regions.first(where: { $0.id == selectedRegionID }) ?? regions[0]
    }

    var hasManualConfig: Bool {
        !manualConfigText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
    }

    init() {
        selectedRegionID = defaults.string(forKey: "selectedRegionID") ?? "de"
        manualConfigText = defaults.string(forKey: "manualConfig") ?? ""
        regions = [
            ServerRegion(id: "de", name: "德国", flag: "🇩🇪", host: defaults.string(forKey: "host_de") ?? "178.18.158.221"),
            ServerRegion(id: "hk", name: "香港", flag: "🇭🇰", host: defaults.string(forKey: "host_hk") ?? "5.181.4.160"),
        ] + FreeNodes.all

        observeTunnelStatus()
        Task { await reloadTunnelManager() }
    }

    deinit {
        if let statusObserver {
            NotificationCenter.default.removeObserver(statusObserver)
        }
    }

    // MARK: - VPN 配置管理

    private func observeTunnelStatus() {
        statusObserver = NotificationCenter.default.addObserver(
            forName: .NEVPNStatusDidChange,
            object: nil,
            queue: .main
        ) { [weak self] note in
            guard let connection = note.object as? NEVPNConnection else { return }
            Task { @MainActor [weak self] in
                self?.mapStatus(connection.status)
            }
        }
    }

    private func reloadTunnelManager() async {
        do {
            let managers = try await NETunnelProviderManager.loadAllFromPreferences()
            guard let manager = managers.first(where: isOurManager) else { return }
            tunnelManager = manager
            mapStatus(manager.connection.status)
        } catch {
            // 尚未配置或未授权时先忽略，点击连接时再报错
        }
    }

    private func loadTunnelManagerForConnect() async throws -> NETunnelProviderManager {
        if let tunnelManager { return tunnelManager }

        let managers = try await NETunnelProviderManager.loadAllFromPreferences()
        if let existing = managers.first(where: isOurManager) {
            tunnelManager = existing
            return existing
        }

        let manager = NETunnelProviderManager()
        tunnelManager = manager
        return manager
    }

    private func isOurManager(_ manager: NETunnelProviderManager) -> Bool {
        (manager.protocolConfiguration as? NETunnelProviderProtocol)?.providerBundleIdentifier == Self.providerBundleIdentifier
    }

    private func mapStatus(_ status: NEVPNStatus) {
        switch status {
        case .connected:
            state = .connected
        case .connecting, .reasserting:
            state = .connecting
        case .disconnecting:
            state = .disconnecting
        case .disconnected, .invalid:
            state = .disconnected
        @unknown default:
            state = .disconnected
        }
    }

    // MARK: - 连接 / 断开

    func toggle() {
        switch state {
        case .disconnected, .failed:
            connect()
        case .connected, .connecting:
            disconnect()
        case .disconnecting:
            break
        }
    }

    func connect() {
        guard state != .connecting, state != .connected else { return }
        state = .connecting
        latency = nil
        Task { await performConnect() }
    }

    func disconnect() {
        guard let connection = tunnelManager?.connection else {
            state = .disconnected
            return
        }
        state = .disconnecting
        connection.stopVPNTunnel()
    }

    private func performConnect() async {
        do {
            let config = try await resolveConfig()
            currentConfig = config
            try await startTunnel(with: config)
        } catch {
            state = .failed(friendlyMessage(error))
        }
    }

    private func resolveConfig() async throws -> WireGuardConfig {
        if let staticConfig = selectedRegion.staticConfig {
            return staticConfig
        }
        if hasManualConfig {
            return try WireGuardConfig(conf: manualConfigText)
        }
        return try await ConfigService().fetchConfig(server: selectedRegion.host)
    }

    private func startTunnel(with config: WireGuardConfig) async throws {
        let manager = try await loadTunnelManagerForConnect()
        let proto = (manager.protocolConfiguration as? NETunnelProviderProtocol) ?? NETunnelProviderProtocol()

        proto.providerBundleIdentifier = Self.providerBundleIdentifier
        proto.serverAddress = config.endpointHost.isEmpty ? selectedRegion.host : config.endpointHost
        proto.providerConfiguration = [Self.tunnelConfigKey: config.confText]

        manager.protocolConfiguration = proto
        manager.localizedDescription = "Global Free VPN"
        manager.isEnabled = true

        try await manager.saveToPreferences()
        try await manager.loadFromPreferences()
        tunnelManager = manager

        try manager.connection.startVPNTunnel()
        state = .connecting
    }

    private func friendlyMessage(_ error: Error) -> String {
        if let urlError = error as? URLError {
            switch urlError.code {
            case .notConnectedToInternet: return "网络未连接"
            case .timedOut: return "连接超时"
            case .cannotFindHost, .dnsLookupFailed: return "无法解析服务器地址"
            case .cannotConnectToHost: return "无法连接服务器"
            default: return "连接服务器失败"
            }
        }
        if let configError = error as? ConfigError {
            return configError.localizedDescription
        }
        let message = error.localizedDescription
        return message.isEmpty ? "VPN 启动失败" : message
    }

    // MARK: - 区域 / 配置

    func switchRegion(to id: String) {
        guard id != selectedRegionID else { return }
        let wasActive = state == .connected || state == .connecting || state == .disconnecting

        selectedRegionID = id
        defaults.set(id, forKey: "selectedRegionID")
        latency = nil
        currentConfig = nil

        if wasActive {
            tunnelManager?.connection.stopVPNTunnel()
            state = .disconnected
            Task {
                try? await Task.sleep(nanoseconds: 500_000_000)
                if self.selectedRegionID == id, self.state == .disconnected {
                    self.connect()
                }
            }
        }
    }

    func setHost(_ host: String, for regionID: String) {
        guard let idx = regions.firstIndex(where: { $0.id == regionID }) else { return }
        regions[idx].host = host
        defaults.set(host, forKey: "host_\(regionID)")
    }

    @discardableResult
    func importManualConfig() -> Bool {
        let text = manualConfigText.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return false }
        do {
            let config = try WireGuardConfig(conf: text)
            currentConfig = config
            defaults.set(text, forKey: "manualConfig")
            state = .disconnected
            return true
        } catch {
            state = .failed("配置格式无效")
            return false
        }
    }

    func clearManualConfig() {
        manualConfigText = ""
        currentConfig = nil
        defaults.removeObject(forKey: "manualConfig")
    }
}
