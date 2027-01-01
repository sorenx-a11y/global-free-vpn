// swift-tools-version: 6.0

import PackageDescription

// xtool 用的 SwiftPM 包装工程：把 iOS App 源码编成 .app / .ipa。
// 与 Confusion-Matrix / ImgDecipher 同款配置：iOS 26 + Swift 5 语言模式，
// 使用 iOS 26 的 Liquid Glass API（glassEffect / GlassEffectContainer / .glass）。
let package = Package(
    name: "GlassVPN",
    platforms: [
        .iOS("26.0"),
    ],
    products: [
        .library(
            name: "GlassVPN",
            targets: ["GlassVPN"]
        ),
    ],
    targets: [
        .target(
            name: "GlassVPN"
        ),
    ],
    swiftLanguageModes: [.v5]
)
