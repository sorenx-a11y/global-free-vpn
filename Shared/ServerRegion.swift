import Foundation

/// 一个服务器区域（对应原「de / hk」切换）。
struct ServerRegion: Identifiable, Hashable, Codable {
    let id: String
    let name: String
    let flag: String
    /// 该区域的配置接口主机（IP 或域名，不含 scheme/端口）。
    let apiHost: String

    var displayName: String { "\(flag)  \(name)" }
}
