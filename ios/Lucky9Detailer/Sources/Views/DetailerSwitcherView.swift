import SwiftUI

struct DetailerSwitcherView: View {
    @EnvironmentObject var session: SessionStore

    var body: some View {
        NavigationStack {
            VStack(alignment: .leading, spacing: 16) {
                Text("Lucky9 Detailer")
                    .font(.title2.weight(.semibold))
                    .foregroundStyle(Theme.ink)
                Text("Select your name to open assigned cars.")
                    .font(.subheadline)
                    .foregroundStyle(Theme.mute)

                if let error = session.errorMessage {
                    OfflineBanner(message: error)
                }

                ForEach(session.detailers) { detailer in
                    Button {
                        session.detailerId = detailer.detailer_id
                        Task { await session.refresh() }
                    } label: {
                        HStack {
                            VStack(alignment: .leading, spacing: 4) {
                                Text(detailer.display_name)
                                    .foregroundStyle(Theme.ink)
                                    .font(.headline)
                                Text("\(detailer.role_label ?? detailer.role ?? "Servicing") · \(detailer.detailer_id)")
                                    .font(.caption)
                                    .foregroundStyle(Theme.mute)
                                    .monospacedDigit()
                            }
                            Spacer()
                            Image(systemName: "chevron.right")
                                .foregroundStyle(Theme.faint)
                        }
                        .luckyCard()
                    }
                }
                Spacer()
            }
            .padding(20)
            .background(Theme.canvas)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    NavigationLink("Settings") { SettingsView() }
                }
            }
        }
    }
}
