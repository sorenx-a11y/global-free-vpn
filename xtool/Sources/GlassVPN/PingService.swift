import Foundation
import Network

/// 延迟测量。iOS 不允许应用直接发 ICMP，故用对 endpoint 的 TCP 连接耗时近似。
enum PingService {
    static func latency(toHost host: String, port: UInt16 = 80) async -> Int? {
        guard !host.isEmpty,
              let p = NWEndpoint.Port(rawValue: port) else { return nil }

        let start = DispatchTime.now().uptimeNanoseconds
        let connection = NWConnection(host: NWEndpoint.Host(host), port: p, using: .tcp)

        let ok = await withTaskCancellationHandler {
            await withCheckedContinuation { (cont: CheckedContinuation<Bool, Never>) in
                let box = ResumeBox(cont)
                connection.stateUpdateHandler = { state in
                    switch state {
                    case .ready: box.resume(true)
                    case .failed, .cancelled: box.resume(false)
                    case .waiting: break
                    default: break
                    }
                }
                connection.start(queue: .global())
                DispatchQueue.global().asyncAfter(deadline: .now() + 1.5) {
                    box.resume(false)
                }
            }
        } onCancel: {
            connection.cancel()
        }

        connection.cancel()
        guard ok else { return nil }
        return Int((DispatchTime.now().uptimeNanoseconds - start) / 1_000_000)
    }
}

/// 保证 continuation 只 resume 一次（ready / failed / 超时 竞争）。
private final class ResumeBox: @unchecked Sendable {
    private let lock = NSLock()
    private var continued = false
    private let cont: CheckedContinuation<Bool, Never>

    init(_ c: CheckedContinuation<Bool, Never>) { cont = c }

    func resume(_ value: Bool) {
        lock.lock()
        if continued { lock.unlock(); return }
        continued = true
        lock.unlock()
        cont.resume(returning: value)
    }
}
