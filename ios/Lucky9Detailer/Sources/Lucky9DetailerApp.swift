import SwiftUI
import UIKit
import UserNotifications

@main
struct Lucky9DetailerApp: App {
    @StateObject private var session = SessionStore()
    @UIApplicationDelegateAdaptor(AppDelegate.self) private var appDelegate

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(session)
                .preferredColorScheme(.dark)
        }
    }
}

final class AppDelegate: NSObject, UIApplicationDelegate, UNUserNotificationCenterDelegate {
    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]? = nil
    ) -> Bool {
        UNUserNotificationCenter.current().delegate = self
        return true
    }

    func userNotificationCenter(
        _ center: UNUserNotificationCenter,
        willPresent notification: UNNotification
    ) async -> UNNotificationPresentationOptions {
        UIApplication.shared.applicationState == .active ? [] : [.banner, .sound]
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

    private var primed = false
    private var seenPendingPhotoIds: Set<String> = []
    private var lastRejectNotes: [String: String] = [:]
    private var lastCarStatus: [String: String] = [:]

    var selectedDetailer: Detailer? {
        detailers.first(where: { $0.detailer_id == detailerId })
    }

    func requestNotificationPermission() async {
        _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound, .badge])
    }

    func refresh() async {
        do {
            _ = try await APIClient.shared.health()
            connected = true
            errorMessage = nil
            detailers = try await APIClient.shared.detailers()
            if !detailerId.isEmpty && !detailers.contains(where: { $0.detailer_id == detailerId }) {
                detailerId = ""
            }
            if detailerId.isEmpty {
                workOrders = []
                primed = false
                seenPendingPhotoIds = []
                lastRejectNotes = [:]
                lastCarStatus = [:]
                return
            }
            let orders = try await APIClient.shared.workOrders(detailerId: detailerId)
            announceChanges(in: orders)
            workOrders = orders
        } catch {
            connected = false
            errorMessage = error.localizedDescription
        }
    }

    private func announceChanges(in orders: [WorkOrder]) {
        let pendingPhotos = orders.flatMap { order in
            order.photo_requests
                .filter { $0.status == "pending" }
                .map { (order, $0) }
        }
        let pendingIds = Set(pendingPhotos.map { $0.1.request_id })
        let rejectNotes = Dictionary(uniqueKeysWithValues: orders.map { ($0.work_order_id, $0.reject_note ?? "") })
        let carStatuses = Dictionary(uniqueKeysWithValues: orders.map { ($0.work_order_id, $0.car_status ?? "") })

        if primed {
            for (order, photo) in pendingPhotos where !seenPendingPhotoIds.contains(photo.request_id) {
                let task = order.tasks.first(where: { $0.task_id == photo.task_id })?.title ?? photo.prompt
                announce("Photo evidence requested for \(order.car_id): \(task)")
            }
            for order in orders {
                let note = order.reject_note ?? ""
                let previousNote = lastRejectNotes[order.work_order_id] ?? ""
                let previousStatus = lastCarStatus[order.work_order_id] ?? ""
                let sentBack = previousStatus == "pending" && order.car_status == "detailing"
                if sentBack || (!note.isEmpty && note != previousNote) {
                    announce(note.isEmpty ? "\(order.car_id) sent back to servicing" : "\(order.car_id) sent back: \(note)")
                }
            }
        }

        primed = true
        seenPendingPhotoIds = pendingIds
        lastRejectNotes = rejectNotes
        lastCarStatus = carStatuses
    }

    private func announce(_ message: String) {
        banner = message
        UINotificationFeedbackGenerator().notificationOccurred(.warning)
        let content = UNMutableNotificationContent()
        content.title = "Lucky9 Detailer"
        content.body = message
        content.sound = .default
        let request = UNNotificationRequest(identifier: UUID().uuidString, content: content, trigger: nil)
        UNUserNotificationCenter.current().add(request)
    }
}
