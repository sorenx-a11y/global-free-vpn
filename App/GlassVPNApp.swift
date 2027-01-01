import SwiftUI

@main
struct GlassVPNApp: App {
    @State private var vpn = VPNManager()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environment(vpn)
                .preferredColorScheme(.dark)
        }
    }
}
