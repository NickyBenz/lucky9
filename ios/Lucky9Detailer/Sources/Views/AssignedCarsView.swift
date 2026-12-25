import SwiftUI

struct AssignedCarsView: View {
    @EnvironmentObject var session: SessionStore

    var openOrders: [WorkOrder] { session.workOrders.filter { $0.status == "open" } }
    var doneOrders: [WorkOrder] { session.workOrders.filter { $0.status == "complete" } }

    var body: some View {
        NavigationStack {
            List {
                if let error = session.errorMessage {
                    OfflineBanner(message: error)
                        .listRowBackground(Color.clear)
                }
                Section("Assigned cars") {
                    if openOrders.isEmpty {
                        Text("No open work orders.")
                            .foregroundStyle(Theme.mute)
                    }
                    ForEach(openOrders) { order in
                        NavigationLink(value: order) {
                            WorkOrderCard(order: order)
                        }
                    }
                }
                Section("Completed") {
                    if doneOrders.isEmpty {
                        Text("No completed work orders.")
                            .foregroundStyle(Theme.mute)
                    }
                    ForEach(doneOrders) { order in
                        NavigationLink(value: order) {
                            WorkOrderCard(order: order)
                        }
                    }
                }
            }
            .scrollContentBackground(.hidden)
            .background(Theme.canvas)
            .navigationTitle(session.selectedDetailer.map { "\($0.display_name) · \($0.role_label ?? $0.role ?? "Servicing")" } ?? "Assigned cars")
            .navigationDestination(for: WorkOrder.self) { order in
                WorkOrderDetailView(orderId: order.work_order_id)
            }
            .refreshable { await session.refresh() }
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Button("Switch") { session.detailerId = "" }
                }
                ToolbarItem(placement: .topBarTrailing) {
                    NavigationLink("Settings") { SettingsView() }
                }
            }
        }
    }
}

struct WorkOrderCard: View {
    let order: WorkOrder

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(order.plate ?? order.car_id)
                    .font(.headline)
                    .monospacedDigit()
                    .foregroundStyle(Theme.ink)
                Spacer()
                if order.pending_photo_count > 0 {
                    Text("Photo requested")
                        .font(.caption2.weight(.semibold))
                        .padding(.horizontal, 8)
                        .padding(.vertical, 4)
                        .background(Theme.alert.opacity(0.16))
                        .foregroundStyle(Theme.alert)
                        .clipShape(Capsule())
                }
            }
            Text("\(order.make ?? "") \(order.model ?? "") · \(order.reason)")
                .font(.caption)
                .foregroundStyle(Theme.mute)
            if order.tasks_total == 0 {
                Text("No tasks")
                    .font(.caption)
                    .foregroundStyle(Theme.ink)
                Text(order.status == "complete" ? "Signed off" : order.car_status == "pending" ? "Waiting for admin review" : "Ready to send back")
                    .font(.caption2)
                    .foregroundStyle(Theme.faint)
            } else {
                ProgressView(value: Double(order.tasks_completed), total: Double(order.tasks_total))
                    .tint(order.status == "complete" ? Theme.earning : Theme.detailing)
                Text(order.progress_label)
                    .font(.caption2)
                    .monospacedDigit()
                    .foregroundStyle(Theme.faint)
            }
        }
        .padding(.vertical, 6)
    }
}
