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

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                if let order {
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
            Text("\(order.reason) · \(order.detailer_name ?? "") · \(order.status)")
                .font(.caption)
                .foregroundStyle(Theme.faint)
        }
        .luckyCard()
    }

    private func checklist(_ order: WorkOrder) -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("TASK CHECKLIST")
                .font(.caption.weight(.semibold))
                .foregroundStyle(Theme.faint)
            ForEach(order.tasks) { task in
                Button {
                    Task { await toggle(task) }
                } label: {
                    HStack {
                        Image(systemName: task.completed ? "checkmark.circle.fill" : "circle")
                            .foregroundStyle(task.completed ? Theme.earning : Theme.mute)
                        Text(task.title)
                            .foregroundStyle(Theme.ink)
                            .strikethrough(task.completed)
                        Spacer()
                    }
                }
                .disabled(order.status != "open")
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
                        HStack {
                            PhotosPicker(selection: $pickerItem, matching: .images) {
                                Text("Photos")
                            }
                            .simultaneousGesture(TapGesture().onEnded { activeRequestId = request.request_id })
                            Button("Camera") {
                                activeRequestId = request.request_id
                                showCamera = true
                            }
                            Button("Attach sample photo") {
                                Task { await uploadSample(request.request_id) }
                            }
                        }
                        .font(.caption.weight(.semibold))
                        .foregroundStyle(Theme.detailing)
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
            Text(order.status == "complete" ? "Work order complete" : "Complete Work Order / Mark Ready")
                .frame(maxWidth: .infinity)
                .padding(.vertical, 12)
                .background(order.can_complete ? Theme.earning : Theme.hover)
                .foregroundStyle(order.can_complete ? Theme.canvas : Theme.faint)
                .clipShape(RoundedRectangle(cornerRadius: 10))
        }
        .disabled(!order.can_complete)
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
            self.order = try await APIClient.shared.setTask(workOrderId: order.work_order_id, taskId: task.task_id, completed: !task.completed)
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
        do {
            _ = try await APIClient.shared.uploadSample(requestId: requestId)
            await load()
            await session.refresh()
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    private func uploadPicked(_ item: PhotosPickerItem?) async {
        guard let item, let requestId = activeRequestId else { return }
        if let data = try? await item.loadTransferable(type: Data.self) {
            do {
                _ = try await APIClient.shared.uploadPhoto(requestId: requestId, imageData: data)
                await load()
                await session.refresh()
            } catch {
                errorMessage = error.localizedDescription
            }
        }
    }

    private func uploadImage(_ image: UIImage) async {
        guard let requestId = activeRequestId, let data = image.jpegData(compressionQuality: 0.8) else { return }
        do {
            _ = try await APIClient.shared.uploadPhoto(requestId: requestId, imageData: data)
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
