# 全球免费 VPN · Glass VPN (iOS)

WireGuard 客户端，iOS 26 / SwiftUI，**液态玻璃 UI + 纯黑白配色**。  
由 TaVPN 1.1 APK 反编译重建：重做界面，保留原有加速渠道与配置获取协议，移除原品牌、广告与 Telegram 引流。

## 当前状态

- ✅ 界面：大圆形连接按钮、地区选择（点按弹出）、状态 + 延迟
- ✅ 真实配置链路：设备密钥 → 注册 → HMAC 签名 → 拉取并解密 WireGuard 配置
- ✅ 加速渠道：德国 `178.18.158.221` / 香港 `5.181.4.160`（端口 `8088`）
- ⚠️ 当前 IPA 由 xtool 构建，仅单 App target，**不含 NetworkExtension 隧道扩展**：
  不会弹出系统「添加 VPN 配置」，也不会真正接管流量。点连接只是拉取配置并把界面置为已连接。
- 真正的系统 VPN 需要 macOS + Xcode 构建 `Tunnel/PacketTunnelProvider.swift` 扩展，
  接入 WireGuardKit，并使用带 Network Extension 权限的证书签名。

## 免费节点（已测速）

在 12 个地区加入了 35 个通过实测的免费 WireGuard 节点（含 7 条非 WARP 配置 + 3 条高速 WARP 配置）：

| 地区 | 数量 | 实测最快 |
| --- | --- | --- |
| 澳大利亚 | 7 | 1.65 MB/s |
| 美国 | 4 | 1.37 MB/s |
| 南非 | 3 | 0.27 MB/s |
| 新加坡 | 3 | 0.42 MB/s |
| 瑞士 | 3 | 0.89 MB/s |
| 塞浦路斯 | 3 | 1.00 MB/s |
| 英国 | 2 | 1.00 MB/s |
| 中国香港 | 2 | 2.36 MB/s |
| 卢森堡 | 2 | 0.47 MB/s |
| 新西兰 | 2 | 0.70 MB/s |
| 北马其顿 | 1 | 0.47 MB/s |
| 中国（WARP） | 3 | 1.47 MB/s |

测速方式：WSL2 Ubuntu 内核 WireGuard 真实建隧道 → 握手成功 → 出口地区校验 → 下载测速
（Cloudflare 3MB，返回 403 的出口回退 OVH 1MB）。免费节点来自公开列表
`BIKPOB/-`、`behnam7596/Sub` 等；实测可用节点为 Windscribe 公开配置，包含 `PresharedKey`。

选择免费节点后，连接直接使用内嵌的完整 WireGuard 配置，不再请求运营商 API；
原有德国 / 香港加速渠道保留在「原加速渠道」分组。免费节点可能随时失效，可在设置页导入自己的 `.conf`。

## 构建（Windows + WSL xtool）

```bash
wsl -d vphone-make -- bash /mnt/c/.../glassvpn/tools/build_with_xtool.sh -c release --ipa
```

前置：`~/xtool-build`（Swift 6.4.4 + xtool 1.26 + Darwin SDK iPhoneOS 26.2）。  
输出：`xtool/xtool/GlassVPN.ipa`；仓库根目录的 `GlassVPN.ipa` 是最近一次构建产物（未签名）。

## 真 VPN 路线（macOS + Xcode）

1. `brew install xcodegen && xcodegen generate`
2. 按 [wireguard-apple](https://github.com/WireGuard/wireguard-apple) 说明构建并链接
   `WireGuardKit` / `WireGuardKitGo` 到 App 与 Tunnel 两个 target
3. 使用支持 `com.apple.developer.networking.networkextension` 的开发者账号签名安装

> `App/`、`Shared/`、`Tunnel/`、`project.yml` 是 XcodeGen 工程蓝图；当前可用的 xtool 源码在 `xtool/Sources/GlassVPN/`。

## 目录结构

```
.
├── GlassVPN.ipa            # 预构建（未签名）
├── tools/build_with_xtool.sh
├── xtool/                  # xtool SwiftPM 工程（当前可构建）
│   ├── xtool.yml
│   ├── Package.swift
│   ├── Info.plist
│   ├── AppIcon.png
│   └── Sources/GlassVPN/   # UI、状态机、ConfigService 协议实现、FreeNodes.swift 免费节点
├── App/ Shared/ Tunnel/    # XcodeGen 工程蓝图（真 VPN 路线）
└── project.yml
```

## 说明

- 原 App 注册使用 Android KeyStore 硬件证明（`AttestHelper`），iOS 无对应实现，
  当前注册请求未携带 `at` 字段；若后端强制校验证明，注册可能失败。
- 无广告、无 Telegram 引流、界面无原应用品牌字样。
