import Foundation
import NetworkExtension
import os

/// 管理 `NETunnelProviderManager`：加载/保存/启停隧道，并观察状态。
@MainActor
@Observable
final class VPNManager {
    var state: VPNState = .disconnected
    var selectedRegion: ServerRegion {
        didSet { AppGroup.selectedRegionID = selectedRegion.id }
    }
    var latency: Int?

    private var manager: NETunnelProviderManager?
    private let ping = PingService()
    private let log = Logger(subsystem: "com.glassvpn.app", category: "VPNManager")

    init() {
        let id = AppGroup.selectedRegionID
        selectedRegion = Constants.regions.first(where: { $0.id == id }) ?? Constants.regions[0]
        observeStatus()
        Task { await reload() }
    }

    // MARK: - Status observation

    private func observeStatus() {
        NotificationCenter.default.addObserver(
            forName: .NEVPNStatusDidChange,
            object: nil,
            queue: .main
        ) { [weak self] note in
            guard let self,
                  let conn = note.object as? NEVPNConnection else { return }
            MainActor.assumeIsolated {
                self.map(conn.status)
            }
        }
    }

    private func map(_ status: NEVPNStatus) {
        switch status {
        case .invalid, .disconnected: state = .disconnected
        case .connecting, .reasserting: state = .connecting
        case .connected: state = .connected
        case .disconnecting: state = .disconnecting
        @unknown default: state = .disconnected
        }
    }

    // MARK: - Setup

    func reload() async {
        manager = await loadOrCreate()
        if let conn = manager?.connection {
            map(conn.status)
        }
    }

    private func loadOrCreate() async -> NETunnelProviderManager? {
        do {
            let managers = try await NETunnelProviderManager.loadAllFromPreferences()
            if let existing = managers.first {
                return existing
            }
            let m = NETunnelProviderManager()
            m.protocolConfiguration = makeProtocol()
            m.localizedDescription = "Global Free VPN"
            m.isEnabled = true
            try await m.saveToPreferences()
            try await m.loadFromPreferences()
            return m
        } catch {
            log.error("loadOrCreate failed: \(error.localizedDescription, privacy: .public)")
            return nil
        }
    }

    private func makeProtocol() -> NETunnelProviderProtocol {
        let proto = NETunnelProviderProtocol()
        proto.providerBundleIdentifier = "com.glassvpn.app.tunnel"
        proto.serverAddress = selectedRegion.apiHost
        proto.providerConfiguration = [Constants.tunnelConfigKey: AppGroup.cachedConfig ?? ""]
        return proto
    }

    // MARK: - Connect / Disconnect

    func connect() async {
        do {
            let config = try await ConfigService().fetchConfig(for: selectedRegion)
            AppGroup.cachedConfig = config.confText

            guard let m = manager else {
                state = .error("无法初始化 VPN")
                return
            }
            if let proto = m.protocolConfiguration as? NETunnelProviderProtocol {
                proto.serverAddress = selectedRegion.apiHost
                proto.providerConfiguration = [Constants.tunnelConfigKey: config.confText]
                m.protocolConfiguration = proto
                m.isEnabled = true
                try await m.saveToPreferences()
            }

            try m.connection.startVPNTunnel()
            state = .connecting
            await measureLatency()
        } catch {
            state = .error(error.localizedDescription)
            log.error("connect failed: \(error.localizedDescription, privacy: .public)")
        }
    }

    func disconnect() {
        manager?.connection.stopVPNTunnel()
        state = .disconnecting
    }

    func switchRegion(to region: ServerRegion) async {
        guard region.id != selectedRegion.id else { return }
        let wasConnected = state == .connected || state == .connecting
        selectedRegion = region
        latency = nil
        if wasConnected {
            disconnect()
            // 等待断开后重连
            try? await Task.sleep(nanoseconds: 500_000_000)
            await connect()
        } else {
            await measureLatency()
        }
    }

    private func measureLatency() async {
        let host = selectedRegion.apiHost
        latency = await ping.latency(toHost: host)
    }
}
