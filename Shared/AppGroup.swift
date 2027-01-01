import Foundation

/// 通过 App Group 在 App 与隧道扩展之间共享数据。
enum AppGroup {
    static let defaults = UserDefaults(suiteName: Constants.appGroupIdentifier)!

    /// 当前选中的区域 id。
    static var selectedRegionID: String {
        get { defaults.string(forKey: "selectedRegionID") ?? Constants.regions[0].id }
        set { defaults.set(newValue, forKey: "selectedRegionID") }
    }

    /// 缓存好的 WireGuard 配置（完整 .conf 文本）。
    static var cachedConfig: String? {
        get { defaults.string(forKey: "cachedConfig") }
        set { defaults.set(newValue, forKey: "cachedConfig") }
    }
}
