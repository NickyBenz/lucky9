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
    @State private var draftImage: UIImage?
    @State private var draftRequestId: String?
    @State private var draftUsesSample = false
    @State private var changingRequestId: String?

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
                    if showsPhotoEvidence(order) {
                        photos(order)
                    }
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
            Task { await stagePicked(item) }
        }
        .sheet(isPresented: $showCamera) {
            CameraPicker { image in
                stageImage(image, sample: false)
            }
        }
    }

    private func header(_ order: WorkOrder) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("\(order.make ?? "") \(order.model ?? "")")
                .font(.title3.weight(.semibold))
            Text("\(order.plate ?? "") · \(order.year ?? 0) · \(order.colour ?? "")")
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
            if order.tasks.isEmpty {
                Text("No tasks")
                    .foregroundStyle(Theme.ink)
                Text(emptyTaskMessage(order))
                    .font(.caption)
                    .foregroundStyle(Theme.mute)
            } else {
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
        }
        .luckyCard()
    }

    private func showsPhotoEvidence(_ order: WorkOrder) -> Bool {
        !evidenceRequests(order).isEmpty
    }

    private func evidenceRequests(_ order: WorkOrder) -> [PhotoRequest] {
        order.photo_requests.filter { request in
            if request.status == "uploaded" { return true }
            guard let taskId = request.task_id else { return true }
            return !order.tasks.contains(where: { $0.task_id == taskId })
        }
    }

    private func photos(_ order: WorkOrder) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("PHOTO EVIDENCE")
                .font(.caption.weight(.semibold))
                .foregroundStyle(Theme.faint)
            ForEach(evidenceRequests(order)) { request in
                VStack(alignment: .leading, spacing: 8) {
                    if let taskId = request.task_id,
                       let task = order.tasks.first(where: { $0.task_id == taskId }) {
                        Text(task.title)
                            .font(.caption)
                            .foregroundStyle(Theme.mute)
                    } else {
                        Text(request.prompt).foregroundStyle(Theme.ink)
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
                        if canReplacePhoto(request, in: order) {
                            if changingRequestId == request.request_id {
                                photoActions(request, replacing: true)
                            } else {
                                Button("Change photo") {
                                    activeRequestId = request.request_id
                                    changingRequestId = request.request_id
                                }
                                .frame(maxWidth: .infinity)
                                .padding(.vertical, 10)
                                .background(Color.white)
                                .foregroundStyle(Color.black)
                                .clipShape(RoundedRectangle(cornerRadius: 8))
                                .font(.caption.weight(.semibold))
                            }
                        }
                    } else if order.status == "open" {
                        photoActions(request)
                    }
                }
                .padding(.vertical, 4)
            }
        }
        .luckyCard()
    }

    private func emptyTaskMessage(_ order: WorkOrder) -> String {
        if order.car_status == "pending" {
            return "This car is waiting for admin review."
        }
        if order.status == "complete" {
            return "This car has been signed off."
        }
        return "This car is ready to send back."
    }

    private func completeButton(_ order: WorkOrder) -> some View {
        let readyToSendBack = order.can_complete || (order.tasks.isEmpty && order.car_status == "detailing" && order.status == "open")
        return Button {
            Task { await complete() }
        } label: {
            Text(
                readyToSendBack
                    ? "Send back"
                    : order.car_status == "pending"
                        ? "Waiting for admin review"
                        : order.status == "complete"
                            ? "Signed off"
                            : "Tick every task to send for review"
            )
                .frame(maxWidth: .infinity)
                .padding(.vertical, 12)
                .background(readyToSendBack ? Color.white : Theme.hover)
                .foregroundStyle(readyToSendBack ? Color.black : Theme.faint)
                .clipShape(RoundedRectangle(cornerRadius: 10))
        }
        .disabled(!readyToSendBack)
    }

    private func pendingPhoto(for task: TaskItem, in order: WorkOrder) -> PhotoRequest? {
        order.photo_requests.first(where: { $0.task_id == task.task_id && $0.status == "pending" })
    }

    private func canReplacePhoto(_ request: PhotoRequest, in order: WorkOrder) -> Bool {
        request.status == "uploaded" && order.status == "open" && !(order.reject_note ?? "").isEmpty
    }

    private func photoActions(_ request: PhotoRequest, replacing: Bool = false) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(replacing ? "Choose a new photo" : "Photo requested")
                .font(.caption)
                .foregroundStyle(Theme.ink)
            if !replacing, let url = APIClient.shared.imageURL(request.previous_image_ref) {
                Text("Previous photo")
                    .font(.caption2)
                    .foregroundStyle(Theme.faint)
                AsyncImage(url: url) { image in
                    image.resizable().scaledToFill()
                } placeholder: {
                    Theme.hover
                }
                .frame(height: 120)
                .clipShape(RoundedRectangle(cornerRadius: 8))
            }
            if draftRequestId == request.request_id, let draftImage {
                Image(uiImage: draftImage)
                    .resizable()
                    .scaledToFill()
                    .frame(maxWidth: .infinity)
                    .frame(height: 160)
                    .clipped()
                    .clipShape(RoundedRectangle(cornerRadius: 8))
                HStack(spacing: 8) {
                    Button("Delete") {
                        clearDraft()
                    }
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 10)
                    .background(Theme.hover)
                    .clipShape(RoundedRectangle(cornerRadius: 8))
                    .disabled(uploading)
                    Button(uploading ? "Sending…" : "Confirm") {
                        Task { await confirmDraft() }
                    }
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 10)
                    .background(Color.white)
                    .foregroundStyle(Color.black)
                    .clipShape(RoundedRectangle(cornerRadius: 8))
                    .disabled(uploading)
                }
            } else {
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
                Button("Attach sample photo") {
                    activeRequestId = request.request_id
                    Task { await stageSample(request) }
                }
                .frame(maxWidth: .infinity)
                .padding(.vertical, 10)
                .background(Color.white)
                .foregroundStyle(Color.black)
                .clipShape(RoundedRectangle(cornerRadius: 8))
                .disabled(uploading)
            }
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

    private func stagePicked(_ item: PhotosPickerItem?) async {
        guard let item else { return }
        guard activeRequestId != nil else {
            errorMessage = "Choose the photo request again, then pick a photo."
            return
        }
        if let data = try? await item.loadTransferable(type: Data.self), let image = UIImage(data: data) {
            stageImage(image, sample: false)
            errorMessage = nil
        } else {
            errorMessage = "Could not read that photo."
        }
        pickerItem = nil
    }

    private func stageImage(_ image: UIImage, sample: Bool) {
        guard let requestId = activeRequestId else { return }
        draftImage = image
        draftRequestId = requestId
        draftUsesSample = sample
    }

    private func stageSample(_ request: PhotoRequest) async {
        activeRequestId = request.request_id
        if let url = APIClient.shared.imageURL(request.sample_image),
           let (data, _) = try? await URLSession.shared.data(from: url),
           let image = UIImage(data: data) {
            stageImage(image, sample: true)
            return
        }
        stageImage(samplePreviewImage(), sample: true)
    }

    private func clearDraft() {
        draftImage = nil
        draftRequestId = nil
        draftUsesSample = false
        pickerItem = nil
    }

    private func confirmDraft() async {
        guard let requestId = draftRequestId else { return }
        uploading = true
        defer { uploading = false }
        do {
            if draftUsesSample {
                _ = try await APIClient.shared.uploadSample(requestId: requestId)
            } else if let data = draftImage?.jpegData(compressionQuality: 0.82) {
                _ = try await APIClient.shared.uploadPhoto(requestId: requestId, imageData: data)
            } else {
                errorMessage = "Could not read that photo."
                return
            }
            errorMessage = nil
            changingRequestId = nil
            clearDraft()
            await load()
            await session.refresh()
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    private func samplePreviewImage() -> UIImage {
        UIImage(named: "SampleCarPhoto") ?? UIImage()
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
