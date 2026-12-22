import Foundation

enum APIError: LocalizedError {
    case invalidURL
    case server(String)
    case decoding

    var errorDescription: String? {
        switch self {
        case .invalidURL: return "Invalid server URL"
        case .server(let message): return message
        case .decoding: return "Could not decode server response"
        }
    }
}

final class APIClient {
    static let shared = APIClient()

    var baseURL: String {
        UserDefaults.standard.string(forKey: "serverURL") ?? "http://localhost:8000/api/v1"
    }

    private func url(_ path: String) throws -> URL {
        guard let url = URL(string: baseURL.trimmingCharacters(in: CharacterSet(charactersIn: "/")) + path) else {
            throw APIError.invalidURL
        }
        return url
    }

    private func request(_ path: String, method: String = "GET", body: Data? = nil, contentType: String = "application/json") async throws -> Data {
        var req = URLRequest(url: try url(path))
        req.httpMethod = method
        req.setValue("detailer_ios", forHTTPHeaderField: "X-Actor-Source")
        if let body {
            req.httpBody = body
            req.setValue(contentType, forHTTPHeaderField: "Content-Type")
        }
        let (data, response) = try await URLSession.shared.data(for: req)
        let code = (response as? HTTPURLResponse)?.statusCode ?? 0
        if code >= 400 {
            if let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
               let err = obj["error"] as? [String: Any],
               let message = err["message"] as? String {
                throw APIError.server(message)
            }
            throw APIError.server("Request failed (\(code))")
        }
        return data
    }

    func health() async throws -> HealthResponse {
        let data = try await request("/health")
        return try JSONDecoder().decode(HealthResponse.self, from: data)
    }

    func detailers() async throws -> [Detailer] {
        let data = try await request("/detailers")
        return try JSONDecoder().decode(DetailersResponse.self, from: data).detailers
    }

    func workOrders(detailerId: String) async throws -> [WorkOrder] {
        let data = try await request("/detailers/\(detailerId)/work-orders")
        struct Wrap: Codable { let work_orders: [WorkOrder] }
        return try JSONDecoder().decode(Wrap.self, from: data).work_orders
    }

    func workOrder(_ id: String) async throws -> WorkOrder {
        let data = try await request("/work-orders/\(id)")
        return try JSONDecoder().decode(WorkOrderResponse.self, from: data).work_order
    }

    func setTask(workOrderId: String, taskId: String, completed: Bool) async throws -> WorkOrder {
        let body = try JSONSerialization.data(withJSONObject: ["completed": completed])
        let data = try await request("/work-orders/\(workOrderId)/tasks/\(taskId)", method: "PATCH", body: body)
        return try JSONDecoder().decode(WorkOrderResponse.self, from: data).work_order
    }

    func complete(workOrderId: String) async throws -> WorkOrder {
        let data = try await request("/work-orders/\(workOrderId)/complete", method: "POST", body: Data("{}".utf8))
        struct Wrap: Codable { let work_order: WorkOrder }
        return try JSONDecoder().decode(Wrap.self, from: data).work_order
    }

    func uploadSample(requestId: String) async throws -> PhotoRequest {
        let data = try await request("/photo-requests/\(requestId)/upload?sample=true", method: "POST", body: Data())
        return try JSONDecoder().decode(PhotoUploadResponse.self, from: data).photo_request
    }

    func uploadPhoto(requestId: String, imageData: Data, filename: String = "evidence.jpg") async throws -> PhotoRequest {
        let boundary = "Lucky9Boundary\(UUID().uuidString)"
        var body = Data()
        body.append("--\(boundary)\r\n".data(using: .utf8)!)
        body.append("Content-Disposition: form-data; name=\"photo\"; filename=\"\(filename)\"\r\n".data(using: .utf8)!)
        body.append("Content-Type: image/jpeg\r\n\r\n".data(using: .utf8)!)
        body.append(imageData)
        body.append("\r\n--\(boundary)--\r\n".data(using: .utf8)!)
        let data = try await request("/photo-requests/\(requestId)/upload", method: "POST", body: body, contentType: "multipart/form-data; boundary=\(boundary)")
        return try JSONDecoder().decode(PhotoUploadResponse.self, from: data).photo_request
    }

    func imageURL(_ ref: String?) -> URL? {
        guard let ref, !ref.isEmpty else { return nil }
        let root = baseURL.replacingOccurrences(of: "/api/v1", with: "")
        return URL(string: root.trimmingCharacters(in: CharacterSet(charactersIn: "/")) + "/uploads/" + ref)
    }
}
