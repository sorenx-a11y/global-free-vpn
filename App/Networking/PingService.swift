import Foundation
import Network

/// 延迟测量。iOS 不允许应用直接发 ICMP，故用对 endpoint 的 TCP 连接耗时近似。
actor PingService {
    func latency(toHost host: String, port: UInt16 = 8088) async -> Int? {
        let start = DispatchTime.now().uptimeNanoseconds
        let connection = NWConnection(
            host: NWEndpoint.Host(host),
            port: NWEndpoint.Port(rawValue: port)!,
            using: .tcp
        )
        defer { connection.cancel() }

        // 1.5s 超时
        let result = await withTaskGroup(of: Bool.self) { group -> Bool in
            group.addTask {
                connection.start(queue: .global())
                return await withCheckedContinuation { cont in
                    connection.stateUpdateHandler = { state in
                        switch state {
                        case .ready: cont.resume(returning: true)
                        case .failed, .cancelled: cont.resume(returning: false)
                        default: break
                        }
                    }
                }
            }
            group.addTask {
                try? await Task.sleep(nanoseconds: 1_500_000_000)
                return false
            }
            // 取第一个返回（成功即 true；超时任务返回 false）
            let first = await group.next() ?? false
            group.cancelAll()
            return first
        }

        guard result else { return nil }
        let end = DispatchTime.now().uptimeNanoseconds
        return Int((end - start) / 1_000_000)
    }
}
