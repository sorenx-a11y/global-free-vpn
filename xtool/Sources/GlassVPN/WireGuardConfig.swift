import Foundation

/// WireGuard 配置模型。可从 JSON 或 .conf 文本解析。
struct WireGuardConfig: Equatable {
    var privateKey: String
    var address: String
    var dns: [String]
    var mtu: Int
    var publicKey: String
    var endpoint: String
    var allowedIPs: [String]
    var persistentKeepalive: Int = 25
    var presharedKey: String? = nil

    /// 生成标准 WireGuard `.conf` 文本。
    var confText: String {
        var lines: [String] = []
        lines.append("[Interface]")
        lines.append("PrivateKey = \(privateKey)")
        lines.append("Address = \(address)")
        lines.append("DNS = \(dns.joined(separator: ", "))")
        lines.append("MTU = \(mtu)")
        lines.append("")
        lines.append("[Peer]")
        if let presharedKey, !presharedKey.isEmpty {
            lines.append("PresharedKey = \(presharedKey)")
        }
        lines.append("PublicKey = \(publicKey)")
        lines.append("Endpoint = \(endpoint)")
        lines.append("AllowedIPs = \(allowedIPs.joined(separator: ", "))")
        lines.append("PersistentKeepalive = \(persistentKeepalive)")
        return lines.joined(separator: "\n")
    }

    /// endpoint 里的主机（去掉端口）。
    var endpointHost: String {
        endpoint.split(separator: ":").first.map(String.init) ?? endpoint
    }
}

extension WireGuardConfig {
    /// 从后端返回的 JSON 解析。
    init(json: [String: Any]) throws {
        guard let privateKey = json["private_key"] as? String,
              let address = json["address"] as? String,
              let publicKey = json["server_public_key"] as? String,
              let endpoint = json["endpoint"] as? String else {
            throw ConfigError.missingFields
        }

        self.privateKey = privateKey
        self.address = address
        self.publicKey = publicKey
        self.endpoint = endpoint
        self.presharedKey = json["preshared_key"] as? String

        if let dns = json["dns"] as? String {
            self.dns = dns.split(separator: ",").map { $0.trimmingCharacters(in: .whitespaces) }
        } else if let dns = json["dns"] as? [String] {
            self.dns = dns
        } else {
            self.dns = ["1.1.1.1"]
        }

        if let mtu = json["mtu"] as? Int { self.mtu = mtu }
        else if let mtu = json["mtu"] as? String, let v = Int(mtu) { self.mtu = v }
        else { self.mtu = 1420 }

        if let ips = json["allowed_ips"] as? String {
            self.allowedIPs = ips.split(separator: ",").map { $0.trimmingCharacters(in: .whitespaces) }
        } else if let ips = json["allowed_ips"] as? [String] {
            self.allowedIPs = ips
        } else {
            self.allowedIPs = ["0.0.0.0/0", "::/0"]
        }
    }

    /// 从标准 `.conf` 文本解析。
    init(conf: String) throws {
        var iface: [String: String] = [:]
        var peer: [String: String] = [:]
        var section = ""
        for rawLine in conf.split(separator: "\n", omittingEmptySubsequences: false) {
            let line = rawLine.trimmingCharacters(in: .whitespaces)
            if line.hasPrefix("[") && line.hasSuffix("]") {
                section = line
                continue
            }
            guard let eq = line.firstIndex(of: "=") else { continue }
            let key = line[..<eq].trimmingCharacters(in: .whitespaces)
            let val = line[line.index(after: eq)...].trimmingCharacters(in: .whitespaces)
            if section == "[Interface]" { iface[key] = val }
            if section == "[Peer]" { peer[key] = val }
        }

        guard let pk = iface["PrivateKey"],
              let addr = iface["Address"],
              let pub = peer["PublicKey"],
              let ep = peer["Endpoint"] else {
            throw ConfigError.missingFields
        }
        self.privateKey = pk
        self.address = addr
        self.publicKey = pub
        self.endpoint = ep
        self.dns = (iface["DNS"] ?? "1.1.1.1").split(separator: ",").map { $0.trimmingCharacters(in: .whitespaces) }
        self.mtu = Int(iface["MTU"] ?? "1420") ?? 1420
        self.allowedIPs = (peer["AllowedIPs"] ?? "0.0.0.0/0, ::/0").split(separator: ",").map { $0.trimmingCharacters(in: .whitespaces) }
        self.persistentKeepalive = Int(peer["PersistentKeepalive"] ?? "25") ?? 25
        self.presharedKey = peer["PresharedKey"] ?? peer["PreSharedKey"]
    }
}

enum ConfigError: Error, LocalizedError {
    case missingFields
    case badResponse
    case unregistered

    var errorDescription: String? {
        switch self {
        case .missingFields: return "配置缺少必要字段"
        case .badResponse: return "服务器响应异常"
        case .unregistered: return "设备未注册"
        }
    }
}
