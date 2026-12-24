import SwiftUI

@main
struct Lucky9DetailerApp: App {
    @StateObject private var session = SessionStore()

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(session)
                .preferredColorScheme(.dark)
        }
    }
}

@MainActor
final class SessionStore: ObservableObject {
    @AppStorage("detailerId") var detailerId: String = ""
    @AppStorage("serverURL") var serverURL: String = "http://localhost:8000/api/v1"
    @Published var detailers: [Detailer] = []
    @Published var workOrders: [WorkOrder] = []
    @Published var connected = false
    @Published var errorMessage: String?
    @Published var banner: String?

    var selectedDetailer: Detailer? {
        detailers.first(where: { $0.detailer_id == detailerId })
    }

    func refresh() async {
        do {
            _ = try await APIClient.shared.health()
            connected = true
            errorMessage = nil
            detailers = try await APIClient.shared.detailers()
            if !detailerId.isEmpty && !detailers.contains(where: { $0.detailer_id == detailerId }) {
                detailerId = ""
                workOrders = []
            }
            if !detailerId.isEmpty {
                workOrders = try await APIClient.shared.workOrders(detailerId: detailerId)
            }
        } catch {
            connected = false
            errorMessage = error.localizedDescription
        }
    }
}
