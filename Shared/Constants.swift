import Foundation

/// 全局常量。全新品牌，不含任何原始应用专属字样。
enum Constants {
    /// App Group 标识，App 与隧道扩展共享配置用。
    static let appGroupIdentifier = "group.com.glassvpn.app"

    /// 隧道配置在 providerConfiguration 中使用的键名。
    static let tunnelConfigKey = "wireguardConfig"

    /// 区域定义。
    static let regions: [ServerRegion] = [
        ServerRegion(id: "de", name: "Germany", flag: "🇩🇪", apiHost: "REPLACE_ME_DE_HOST"),
        ServerRegion(id: "hk", name: "Hong Kong", flag: "🇭🇰", apiHost: "REPLACE_ME_HK_HOST"),
    ]
}
