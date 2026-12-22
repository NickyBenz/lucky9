import SwiftUI

struct SettingsView: View {
    @EnvironmentObject var session: SessionStore
    @State private var draftURL = ""

    var body: some View {
        Form {
            Section("Server URL") {
                TextField("http://localhost:8000/api/v1", text: $draftURL)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                    .monospacedDigit()
                Button("Save and reconnect") {
                    session.serverURL = draftURL
                    Task { await session.refresh() }
                }
            }
            Section("Session") {
                Text(session.selectedDetailer.map { "\($0.display_name) (\($0.detailer_id))" } ?? "No detailer selected")
                Text(session.connected ? "Connected" : "Disconnected")
                    .foregroundStyle(session.connected ? Theme.earning : Theme.alert)
            }
            Section("Simulator") {
                Text("Default URL is http://localhost:8000/api/v1. On a physical iPhone, use your Mac LAN IP.")
                    .font(.caption)
                    .foregroundStyle(Theme.mute)
            }
        }
        .scrollContentBackground(.hidden)
        .background(Theme.canvas)
        .navigationTitle("Settings")
        .onAppear { draftURL = session.serverURL }
    }
}

struct OfflineBanner: View {
    @EnvironmentObject var session: SessionStore
    let message: String

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Backend unreachable")
                .font(.headline)
                .foregroundStyle(Theme.alert)
            Text(session.serverURL)
                .font(.caption)
                .monospacedDigit()
                .foregroundStyle(Theme.mute)
            Text(message)
                .font(.caption)
                .foregroundStyle(Theme.mute)
            HStack {
                Button("Retry") { Task { await session.refresh() } }
                NavigationLink("Server URL") { SettingsView() }
            }
            .font(.caption.weight(.semibold))
        }
        .luckyCard()
    }
}
