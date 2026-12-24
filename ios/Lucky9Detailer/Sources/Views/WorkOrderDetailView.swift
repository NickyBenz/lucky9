import PhotosUI
import SwiftUI
import UIKit

struct WorkOrderDetailView: View {
    let orderId: String
    @EnvironmentObject var session: SessionStore
    @State private var order: WorkOrder?
    @State private var errorMessage: String?
    @State private var pickerItem: PhotosPickerItem?
    @State private var showCamera = false
    @State private var activeRequestId: String?
    @State private var uploading = false

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                if let order {
                    if let errorMessage {
                        Text(errorMessage)
                            .font(.caption)
                            .foregroundStyle(Theme.alert)
                            .luckyCard()
                    }
                    header(order)
                    checklist(order)
                    photos(order)
                    completeButton(order)
                } else if let errorMessage {
                    OfflineBanner(message: errorMessage)
                } else {
                    ProgressView().tint(Theme.detailing)
                }
            }
            .padding(16)
        }
        .background(Theme.canvas)
        .navigationTitle(order?.car_id ?? "Work order")
        .task { await load() }
        .onChange(of: session.workOrders) { _, _ in
            Task { await load() }
        }
        .onChange(of: pickerItem) { _, item in
            Task { await uploadPicked(item) }
        }
        .sheet(isPresented: $showCamera) {
            CameraPicker { image in
                Task { await uploadImage(image) }
            }
        }
    }

    private func header(_ order: WorkOrder) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("\(order.make ?? "") \(order.model ?? "")")
                .font(.title3.weight(.semibold))
            Text("\(order.car_id) · \(order.plate ?? "") · \(order.year ?? 0) · \(order.colour ?? "")")
                .font(.caption)
                .monospacedDigit()
                .foregroundStyle(Theme.mute)
            Text("\(order.reason) · \(order.detailer_name ?? "")\(order.detailer_role.map { " · \($0)" } ?? "") · \(order.car_status ?? order.status)")
                .font(.caption)
                .foregroundStyle(Theme.faint)
            if let note = order.reject_note, !note.isEmpty {
                Text("Sent back: \(note)")
                    .font(.caption)
                    .foregroundStyle(Theme.ink)
            }
        }
        .luckyCard()
    }

    private var lockedForReview: Bool {
        order?.car_status == "pending"
    }

    private func checklist(_ order: WorkOrder) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("TASK CHECKLIST")
                .font(.caption.weight(.semibold))
                .foregroundStyle(Theme.faint)
            ForEach(order.tasks) { task in
                VStack(alignment: .leading, spacing: 8) {
                    Button {
                        Task { await toggle(task) }
                    } label: {
                        HStack {
                            Image(systemName: task.status == "done" || task.completed ? "checkmark.circle.fill" : "circle")
                                .foregroundStyle(task.status == "done" || task.completed ? Theme.earning : Theme.mute)
                            VStack(alignment: .leading, spacing: 2) {
                                Text(task.title)
                                    .foregroundStyle(Theme.ink)
                                Text(task.status_label ?? task.status ?? "In maintenance")
                                    .font(.caption2)
                                    .foregroundStyle(Theme.faint)
                            }
                            Spacer()
                        }
                    }
                    .disabled(order.status != "open" || lockedForReview || task.status == "done" || task.completed)
                    if let request = pendingPhoto(for: task, in: order) {
                        photoActions(request)
                    }
                }
            }
            Text(order.progress_label)
                .font(.caption)
                .monospacedDigit()
                .foregroundStyle(Theme.mute)
        }
        .luckyCard()
    }

    private func photos(_ order: WorkOrder) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("PHOTO EVIDENCE")
                .font(.caption.weight(.semibold))
                .foregroundStyle(Theme.faint)
            if order.photo_requests.isEmpty {
                Text("No photo requests for this work order.")
                    .font(.caption)
                    .foregroundStyle(Theme.mute)
            }
            ForEach(order.photo_requests) { request in
                VStack(alignment: .leading, spacing: 8) {
                    Text(request.prompt).foregroundStyle(Theme.ink)
                    if let taskId = request.task_id, let task = order.tasks.first(where: { $0.task_id == taskId }) {
                        Text(task.title)
                            .font(.caption)
                            .foregroundStyle(Theme.mute)
                    }
                    Text(request.requested_by == "simulated_random" ? "Requested at random" : "Requested by admin")
                        .font(.caption)
                        .foregroundStyle(Theme.mute)
                    if request.status == "uploaded", let url = APIClient.shared.imageURL(request.image_ref) {
                        AsyncImage(url: url) { image in
                            image.resizable().scaledToFill()
                        } placeholder: {
                            Theme.hover
                        }
                        .frame(height: 140)
                        .clipShape(RoundedRectangle(cornerRadius: 8))
                        Text(request.uploaded_at ?? "")
                            .font(.caption2)
                            .monospacedDigit()
                            .foregroundStyle(Theme.faint)
                    } else if order.status == "open" {
                        photoActions(request)
                    }
                }
                .padding(.vertical, 4)
            }
        }
        .luckyCard()
    }

    private func completeButton(_ order: WorkOrder) -> some View {
        Button {
            Task { await complete() }
        } label: {
            Text(order.car_status == "pending" ? "Waiting for admin review" : order.status == "complete" ? "Signed off" : "Tick every task to send for review")
                .frame(maxWidth: .infinity)
                .padding(.vertical, 12)
                .background(Theme.hover)
                .foregroundStyle(Theme.faint)
                .clipShape(RoundedRectangle(cornerRadius: 10))
        }
        .disabled(true)
    }

    private func pendingPhoto(for task: TaskItem, in order: WorkOrder) -> PhotoRequest? {
        order.photo_requests.first(where: { $0.task_id == task.task_id && $0.status == "pending" })
    }

    private func photoActions(_ request: PhotoRequest) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Photo requested: \(request.prompt)")
                .font(.caption)
                .foregroundStyle(Theme.ink)
            HStack(spacing: 8) {
                PhotosPicker(selection: Binding(
                    get: { pickerItem },
                    set: { item in
                        activeRequestId = request.request_id
                        pickerItem = item
                    }
                ), matching: .images) {
                    Text("Choose photo")
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 8)
                        .background(Theme.hover)
                        .clipShape(RoundedRectangle(cornerRadius: 8))
                }
                Button("Camera") {
                    activeRequestId = request.request_id
                    showCamera = true
                }
                .frame(maxWidth: .infinity)
                .padding(.vertical, 8)
                .background(Theme.hover)
                .clipShape(RoundedRectangle(cornerRadius: 8))
            }
            Button(uploading ? "Uploading…" : "Attach sample photo") {
                Task { await uploadSample(request.request_id) }
            }
            .frame(maxWidth: .infinity)
            .padding(.vertical, 10)
            .background(Color.white)
            .foregroundStyle(Color.black)
            .clipShape(RoundedRectangle(cornerRadius: 8))
            .disabled(uploading)
        }
        .font(.caption.weight(.semibold))
        .foregroundStyle(Theme.ink)
    }

    private func load() async {
        do {
            order = try await APIClient.shared.workOrder(orderId)
            errorMessage = nil
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    private func toggle(_ task: TaskItem) async {
        guard let order, order.status == "open" else { return }
        do {
            self.order = try await APIClient.shared.setTask(workOrderId: order.work_order_id, taskId: task.task_id, completed: true)
            UIImpactFeedbackGenerator(style: .light).impactOccurred()
            await session.refresh()
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    private func complete() async {
        do {
            order = try await APIClient.shared.complete(workOrderId: orderId)
            UINotificationFeedbackGenerator().notificationOccurred(.success)
            await session.refresh()
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    private func uploadSample(_ requestId: String) async {
        uploading = true
        defer { uploading = false }
        do {
            _ = try await APIClient.shared.uploadSample(requestId: requestId)
            errorMessage = nil
            pickerItem = nil
            await load()
            await session.refresh()
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    private func uploadPicked(_ item: PhotosPickerItem?) async {
        guard let item else { return }
        guard let requestId = activeRequestId else {
            errorMessage = "Choose the photo request again, then pick a photo."
            return
        }
        uploading = true
        defer { uploading = false }
        if let data = try? await item.loadTransferable(type: Data.self) {
            let jpeg = UIImage(data: data)?.jpegData(compressionQuality: 0.82) ?? data
            do {
                _ = try await APIClient.shared.uploadPhoto(requestId: requestId, imageData: jpeg)
                errorMessage = nil
                pickerItem = nil
                await load()
                await session.refresh()
            } catch {
                errorMessage = error.localizedDescription
            }
        } else {
            errorMessage = "Could not read that photo."
        }
    }

    private func uploadImage(_ image: UIImage) async {
        guard let requestId = activeRequestId, let data = image.jpegData(compressionQuality: 0.82) else { return }
        uploading = true
        defer { uploading = false }
        do {
            _ = try await APIClient.shared.uploadPhoto(requestId: requestId, imageData: data)
            errorMessage = nil
            await load()
            await session.refresh()
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}

struct CameraPicker: UIViewControllerRepresentable {
    var onImage: (UIImage) -> Void
    @Environment(\.dismiss) private var dismiss

    func makeUIViewController(context: Context) -> UIImagePickerController {
        let picker = UIImagePickerController()
        picker.sourceType = UIImagePickerController.isSourceTypeAvailable(.camera) ? .camera : .photoLibrary
        picker.delegate = context.coordinator
        return picker
    }

    func updateUIViewController(_ uiViewController: UIImagePickerController, context: Context) {}

    func makeCoordinator() -> Coordinator { Coordinator(parent: self) }

    final class Coordinator: NSObject, UINavigationControllerDelegate, UIImagePickerControllerDelegate {
        let parent: CameraPicker
        init(parent: CameraPicker) { self.parent = parent }
        func imagePickerControllerDidCancel(_ picker: UIImagePickerController) {
            parent.dismiss()
        }
        func imagePickerController(_ picker: UIImagePickerController, didFinishPickingMediaWithInfo info: [UIImagePickerController.InfoKey: Any]) {
            if let image = info[.originalImage] as? UIImage {
                parent.onImage(image)
            }
            parent.dismiss()
        }
    }
}
