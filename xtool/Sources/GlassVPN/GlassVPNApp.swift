import SwiftUI

@main
struct GlassVPNApp: App {
    @StateObject private var vpn = VPNController()

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(vpn)
                .preferredColorScheme(.dark)
        }
    }
}
