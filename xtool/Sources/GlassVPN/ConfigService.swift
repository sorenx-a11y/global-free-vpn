import Foundation
import CryptoKit
import Security

/// 后端配置渠道客户端：完整复刻原客户端的 WireGuard 配置获取协议。
///
/// 流程：设备密钥(dev_secret) → 注册(/api/register, RSA+HMAC) → 签名拉配置(/api/wg/new) → 解密。
/// 服务器渠道：德国 178.18.158.221 / 香港 5.181.4.160（端口 8088）。
struct ConfigService {
    private let defaults = UserDefaults.standard

    // 协议常量（必须与后端一致）
    private let port = 8088
    private let signPrefix = "tavpn-sign|"
    private let devicePrefix = "tavpn-device|"
    private let reqPrefix = "tavpn-req-v1|"
    private let regPrefix = "tavpn-reg-v1|"
    private let encKeyLabel = "tavpn-enc-v1"
    private let macKeyLabel = "tavpn-mac-v1"
    private let registerHMACKey = "Tv9xQ2mK7pR4sL8wZ3nB6yH1cF5jD0aE"
    private let rsaPublicKeyB64 = "MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAk1cdOJI3JEF+g+06nYxGWXS86HLKFnW+Ep5pPYQnB52xt59lBhFvnJHamYntPbCf9ZqUNQMFo+k1g2NL0tYF/PKjlrUActdzm2BgMzTvJUYsQKCzoW3i8yWOcM4zCymQPaZSkXMy9cNnj2/apvS0TdHXtvm8ckiduWgSkgUW6lWTtDqfoA/90fKwsgVxLKqp1mW2Ixi8etDVNHd5mwVbb1h90m2TKXNvE5YTyPVYwYJlPlt6SLPp3ZKDLN1vXDQmMOT/zCsB/yIgWqXn7O2jgznq+uwAOXnrX84Sv4EK30853Ql6n1jdFGspjXq90IpVfKt1Y8Si38/W4zjaEiAE1wIDAQAB"

    private let session: URLSession = {
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForRequest = 15
        config.timeoutIntervalForResource = 15
        return URLSession(configuration: config)
    }()

    // MARK: - 对外入口

    func fetchConfig(server: String) async throws -> WireGuardConfig {
        let secret = deviceSecret()
        let deviceID = deviceIdentifier(secret: secret)

        if !defaults.bool(forKey: "reg_\(server)") {
            try await register(server: server, secret: secret)
            defaults.set(true, forKey: "reg_\(server)")
        }

        do {
            return try await requestConfig(server: server, deviceID: deviceID, secret: secret)
        } catch ConfigError.unregistered {
            defaults.set(false, forKey: "reg_\(server)")
            try await register(server: server, secret: secret)
            defaults.set(true, forKey: "reg_\(server)")
            return try await requestConfig(server: server, deviceID: deviceID, secret: secret)
        }
    }

    // MARK: - 设备密钥 / 设备 ID

    private func deviceSecret() -> Data {
        if let existing = defaults.string(forKey: "dev_secret"),
           let data = Data(base64Encoded: existing) {
            return data
        }
        var bytes = [UInt8](repeating: 0, count: 32)
        _ = SecRandomCopyBytes(kSecRandomDefault, bytes.count, &bytes)
        let data = Data(bytes)
        defaults.set(data.base64EncodedString(), forKey: "dev_secret")
        return data
    }

    private func deviceIdentifier(secret: Data) -> String {
        let digest = sha256("tavpn-device|".data(using: .utf8)! + secret)
        return String(hex(digest).prefix(32))
    }

    // MARK: - 注册

    private func register(server: String, secret: Data) async throws {
        let ts = Int(Date().timeIntervalSince1970)
        let nonce = randomHex(16)
        let secretB64 = secret.base64EncodedString()

        let inner = "{\"s\":\"\(secretB64)\",\"t\":\(ts),\"n\":\"\(nonce)\"}"
        guard let innerData = inner.data(using: .utf8),
              let ciphertext = rsaEncryptPKCS1(innerData, publicKeyBase64: rsaPublicKeyB64) else {
            throw ConfigError.badResponse
        }
        let cipherB64 = ciphertext.base64EncodedString()

        let sigMessage = "\(regPrefix)\(ts)|\(nonce)|\(cipherB64)"
        let sig = hex(hmacSHA256(key: registerHMACKey.data(using: .utf8)!, data: sigMessage.data(using: .utf8)!))

        var request = URLRequest(url: try makeURL(server: server, path: "/api/register"))
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue(String(ts), forHTTPHeaderField: "X-Ts")
        request.setValue(nonce, forHTTPHeaderField: "X-Nonce")
        request.setValue(sig, forHTTPHeaderField: "X-App-Sig")
        request.setValue("7", forHTTPHeaderField: "X-Ver")
        request.httpBody = "{\"d\":\"\(cipherB64)\"}".data(using: .utf8)

        let (data, response) = try await session.data(for: request)
        guard let http = response as? HTTPURLResponse, http.statusCode == 200 else {
            throw ConfigError.badResponse
        }
        if let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
           let serverTime = obj["server_time"] as? Double, serverTime > 0 {
            let clockOff = Int64(serverTime) - Int64(Date().timeIntervalSince1970)
            defaults.set(clockOff, forKey: "clock_off")
        }
    }

    // MARK: - 拉取配置

    private func requestConfig(server: String, deviceID: String, secret: Data) async throws -> WireGuardConfig {
        let clockOff = Int64(defaults.object(forKey: "clock_off") as? Double ?? 0)
        let ts = Int64(Date().timeIntervalSince1970) + clockOff
        let nonce = randomHex(16)

        let body = Data("{}".utf8)
        let bodyHash = hex(sha256(body))

        let keyDigest = sha256("tavpn-sign|".data(using: .utf8)! + secret)
        let sigMessage = "\(reqPrefix)\(deviceID)|\(ts)|\(nonce)|/api/wg/new|\(bodyHash)"
        let sig = hex(hmacSHA256(key: keyDigest, data: sigMessage.data(using: .utf8)!))

        var request = URLRequest(url: try makeURL(server: server, path: "/api/wg/new"))
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue(deviceID, forHTTPHeaderField: "X-Device")
        request.setValue(String(ts), forHTTPHeaderField: "X-Ts")
        request.setValue(nonce, forHTTPHeaderField: "X-Nonce")
        request.setValue(sig, forHTTPHeaderField: "X-Sig")
        request.setValue("7", forHTTPHeaderField: "X-Ver")
        request.httpBody = body

        let (data, response) = try await session.data(for: request)
        guard let http = response as? HTTPURLResponse else { throw ConfigError.badResponse }
        if http.statusCode == 401 || http.statusCode == 403 {
            throw ConfigError.unregistered
        }
        guard http.statusCode == 200 else { throw ConfigError.badResponse }

        var json = try JSONSerialization.jsonObject(with: data) as? [String: Any] ?? [:]
        if (json["enc"] as? Bool) == true {
            json = try decryptResponse(json: json, keyDigest: keyDigest)
        }
        return try WireGuardConfig(json: json)
    }

    // MARK: - 响应解密（HMAC 流密码）

    private func decryptResponse(json: [String: Any], keyDigest: Data) throws -> [String: Any] {
        guard let iv = Data(base64Encoded: json["iv"] as? String ?? ""),
              let ct = Data(base64Encoded: json["ct"] as? String ?? ""),
              let tag = json["tag"] as? String else {
            throw ConfigError.badResponse
        }

        let macKey = hmacSHA256(key: keyDigest, data: macKeyLabel.data(using: .utf8)!)
        let mac = hmacSHA256(key: macKey, data: iv + ct)
        guard hex(mac).caseInsensitiveCompare(tag) == .orderedSame else {
            throw ConfigError.badResponse
        }

        let encKey = hmacSHA256(key: keyDigest, data: encKeyLabel.data(using: .utf8)!)
        var plain = Data()
        var offset = 0
        var counter = 0
        while offset < ct.count {
            var counterBlock = iv
            counterBlock.append(contentsOf: withUnsafeBytes(of: UInt32(counter).bigEndian) { Data($0) })
            let keystream = hmacSHA256(key: encKey, data: counterBlock)
            let remaining = ct.count - offset
            let blockLen = min(keystream.count, remaining)
            for i in 0..<blockLen {
                plain.append(ct[ct.startIndex + offset + i] ^ keystream[keystream.startIndex + i])
            }
            offset += blockLen
            counter += 1
        }

        guard let obj = try? JSONSerialization.jsonObject(with: plain) as? [String: Any] else {
            throw ConfigError.badResponse
        }
        return obj
    }

    // MARK: - 工具

    private func makeURL(server: String, path: String) throws -> URL {
        var components = URLComponents()
        components.scheme = "http"
        components.host = server
        components.port = port
        components.path = path
        guard let url = components.url else { throw ConfigError.badResponse }
        return url
    }

    private func randomHex(_ count: Int) -> String {
        var bytes = [UInt8](repeating: 0, count: count)
        _ = SecRandomCopyBytes(kSecRandomDefault, count, &bytes)
        return hex(Data(bytes))
    }
}

// MARK: - 加密原语

private func sha256(_ data: Data) -> Data {
    Data(SHA256.hash(data: data))
}

private func hmacSHA256(key: Data, data: Data) -> Data {
    let symmetricKey = SymmetricKey(data: key)
    return Data(HMAC<SHA256>.authenticationCode(for: data, using: symmetricKey))
}

private func hex(_ data: Data) -> String {
    data.map { String(format: "%02x", $0) }.joined()
}

private func rsaEncryptPKCS1(_ plaintext: Data, publicKeyBase64: String) -> Data? {
    guard let der = Data(base64Encoded: publicKeyBase64) else { return nil }
    let attributes: [String: Any] = [
        kSecAttrKeyType as String: kSecAttrKeyTypeRSA,
        kSecAttrKeyClass as String: kSecAttrKeyClassPublic,
    ]
    guard let key = SecKeyCreateWithData(der as CFData, attributes as CFDictionary, nil) else {
        return nil
    }
    var error: Unmanaged<CFError>?
    guard let encrypted = SecKeyCreateEncryptedData(key, .rsaEncryptionPKCS1, plaintext as CFData, &error) else {
        return nil
    }
    return encrypted as Data
}
