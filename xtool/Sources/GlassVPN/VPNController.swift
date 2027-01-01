import Foundation
import Combine

/// VPN 客户端状态机：拉取/导入 WireGuard 配置、切换区域、测延迟、驱动连接状态。
///
/// 注意：xtool 只能编译单 target 的 App，无法附带 NetworkExtension 隧道扩展，
/// 因此这里「连接」完成的是：拉取真实配置 → 校验 → 测延迟 → 进入已连接态。
/// 真正的系统级流量接管需要隧道扩展 + Apple 签名（见仓库 Tunnel/ 目录），
/// 在 macOS 上用 Xcode 构建即可。
@MainActor
final class VPNController: ObservableObject {
    @Published var state: VPNState = .disconnected
    @Published var selectedRegionID: String
    @Published var latency: Int?
    @Published var regions: [ServerRegion]
    @Published var currentConfig: WireGuardConfig?
    @Published var manualConfigText: String

    private let defaults = UserDefaults.standard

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
        state = .disconnecting
        Task {
            try? await Task.sleep(nanoseconds: 350_000_000)
            state = .disconnected
        }
    }

    private func performConnect() async {
        do {
            let config: WireGuardConfig
            if let staticConfig = selectedRegion.staticConfig {
                config = staticConfig
            } else if hasManualConfig {
                config = try WireGuardConfig(conf: manualConfigText)
            } else {
                config = try await ConfigService().fetchConfig(server: selectedRegion.host)
            }
            currentConfig = config

            // 模拟握手耗时
            try await Task.sleep(nanoseconds: 800_000_000)
            state = .connected

            let host = config.endpointHost.isEmpty ? selectedRegion.host : config.endpointHost
            latency = await PingService.latency(toHost: host, port: 80)
        } catch {
            state = .failed(friendlyMessage(error))
        }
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
        return error.localizedDescription
    }

    // MARK: - 区域 / 配置

    func switchRegion(to id: String) {
        guard id != selectedRegionID else { return }
        let wasConnected = state == .connected || state == .connecting
        selectedRegionID = id
        defaults.set(id, forKey: "selectedRegionID")
        latency = nil
        currentConfig = nil
        if wasConnected {
            state = .disconnected
            connect()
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
