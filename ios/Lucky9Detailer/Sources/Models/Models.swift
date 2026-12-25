import Foundation

struct Detailer: Codable, Identifiable, Hashable {
    var id: String { detailer_id }
    let detailer_id: String
    let display_name: String
    let shift: String
    let role: String?
    let role_label: String?
}

struct DetailersResponse: Codable {
    let detailers: [Detailer]
}

struct TaskItem: Codable, Identifiable, Hashable {
    var id: String { task_id }
    let task_id: String
    let title: String
    var completed: Bool
    let completed_at: String?
    var status: String?
    var status_label: String?
}

struct PhotoRequest: Codable, Identifiable, Hashable {
    var id: String { request_id }
    let request_id: String
    let work_order_id: String
    let task_id: String?
    let car_id: String
    let requested_by: String
    let prompt: String
    var status: String
    var image_ref: String?
    var previous_image_ref: String?
    var sample_image: String?
    let requested_at: String
    var uploaded_at: String?
}

struct WorkOrder: Codable, Identifiable, Hashable {
    var id: String { work_order_id }
    let work_order_id: String
    let car_id: String
    let detailer_id: String
    let reason: String
    var status: String
    var tasks: [TaskItem]
    let opened_at: String
    var completed_at: String?
    var tasks_completed: Int
    var tasks_total: Int
    var progress_label: String
    var pending_photo_count: Int
    var photo_requests: [PhotoRequest]
    var can_complete: Bool
    var car_status: String?
    var reject_note: String?
    let plate: String?
    let make: String?
    let model: String?
    let year: Int?
    let colour: String?
    let detailer_name: String?
    let detailer_role: String?
}

struct WorkOrdersResponse: Codable {
    let work_orders: [WorkOrder]
}

struct WorkOrderResponse: Codable {
    let work_order: WorkOrder
}

struct PhotoUploadResponse: Codable {
    let photo_request: PhotoRequest
}

struct HealthResponse: Codable {
    let status: String
    let mongo: Bool
}
