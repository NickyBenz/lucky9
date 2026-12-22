import SwiftUI

struct RootView: View {
    @EnvironmentObject var session: SessionStore
    @StateObject private var events = EventStreamService()

    var body: some View {
        Group {
            if session.detailerId.isEmpty {
                DetailerSwitcherView()
            } else {
                AssignedCarsView()
            }
        }
        .background(Theme.canvas.ignoresSafeArea())
        .task {
            await session.refresh()
            events.onEvent = {
                Task { await session.refresh() }
            }
            events.start()
        }
        .onReceive(Timer.publish(every: 3, on: .main, in: .common).autoconnect()) { _ in
            Task { await session.refresh() }
        }
        .onChange(of: session.workOrders.map(\.pending_photo_count).reduce(0, +)) { old, new in
            if new > old {
                session.banner = "New photo evidence request"
                UIImpactFeedbackGenerator(style: .medium).impactOccurred()
            }
        }
    }
}
