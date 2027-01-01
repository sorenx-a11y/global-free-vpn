import Foundation

/// 从后端拉取 WireGuard 配置。
///
/// 默认约定：`GET/POST http://<host>:8088/api/wg/new`，返回 JSON
/// （`private_key/address/dns/mtu/server_public_key/endpoint/allowed_ips`）
/// 或纯 `.conf` 文本。把下面的常量替换成你自己的后端即可。
struct ConfigService {
    var port: Int = 8088
    var path: String = "/api/wg/new"
    /// 可选签名头（若后端要求鉴权/防滥用）。默认留空。
    var signer: RequestSigner? = nil

    private let session: URLSession

    init() {
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForRequest = 15
        config.timeoutIntervalForResource = 15
        session = URLSession(configuration: config)
    }

    func fetchConfig(for region: ServerRegion) async throws -> WireGuardConfig {
        var components = URLComponents()
        components.scheme = "http"
        components.host = region.apiHost
        components.port = port
        components.path = path
        guard let url = components.url else { throw ConfigError.badResponse }

        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = Data("{}".utf8)

        if let signer {
            signer.sign(&request)
        }

        let (data, response) = try await session.data(for: request)
        guard let http = response as? HTTPURLResponse else { throw ConfigError.badResponse }
        guard http.statusCode == 200 else { throw ConfigError.badResponse }

        // 尝试 JSON
        if let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any] {
            return try WireGuardConfig(json: obj)
        }
        // 否则视为 .conf 文本
        if let text = String(data: data, encoding: .utf8), text.contains("[Interface]") {
            return try WireGuardConfig(conf: text)
        }
        throw ConfigError.badResponse
    }
}

/// 可选请求签名。需要鉴权时实现；默认后端无需签名。
protocol RequestSigner {
    func sign(_ request: inout URLRequest)
}
