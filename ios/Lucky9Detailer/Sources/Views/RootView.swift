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
        .overlay(alignment: .top) {
            if let banner = session.banner {
                Text(banner)
                    .font(.caption.weight(.semibold))
                    .foregroundStyle(Theme.ink)
                    .padding(.horizontal, 14)
                    .padding(.vertical, 10)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .background(Theme.surface)
                    .overlay(
                        RoundedRectangle(cornerRadius: 10)
                            .stroke(Theme.hairline, lineWidth: 1)
                    )
                    .clipShape(RoundedRectangle(cornerRadius: 10))
                    .padding(.horizontal, 16)
                    .padding(.top, 108)
                    .onTapGesture { session.banner = nil }
                    .task(id: banner) {
                        try? await Task.sleep(nanoseconds: 6_000_000_000)
                        if session.banner == banner {
                            session.banner = nil
                        }
                    }
            }
        }
        .task {
            await session.requestNotificationPermission()
            await session.refresh()
            events.onEvent = {
                Task { await session.refresh() }
            }
            events.start()
        }
        .onReceive(Timer.publish(every: 3, on: .main, in: .common).autoconnect()) { _ in
            Task { await session.refresh() }
        }
        .onChange(of: session.detailerId) { _, _ in
            Task { await session.refresh() }
        }
    }
}
