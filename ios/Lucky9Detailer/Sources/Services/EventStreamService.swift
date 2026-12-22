import Foundation

@MainActor
final class EventStreamService: ObservableObject {
    @Published var connected = false
    @Published var lastEvent = ""
    var onEvent: (() -> Void)?

    private var task: Task<Void, Never>?

    func start() {
        stop()
        task = Task { [weak self] in
            await self?.listen()
        }
    }

    func stop() {
        task?.cancel()
        task = nil
        connected = false
    }

    private func listen() async {
        let base = APIClient.shared.baseURL.trimmingCharacters(in: CharacterSet(charactersIn: "/"))
        guard let url = URL(string: base + "/events") else { return }
        var request = URLRequest(url: url)
        request.setValue("text/event-stream", forHTTPHeaderField: "Accept")
        request.timeoutInterval = 3600
        do {
            let (bytes, response) = try await URLSession.shared.bytes(for: request)
            connected = (response as? HTTPURLResponse)?.statusCode == 200
            for try await line in bytes.lines {
                if Task.isCancelled { break }
                if line.hasPrefix("event:") {
                    lastEvent = String(line.dropFirst(6)).trimmingCharacters(in: .whitespaces)
                    if lastEvent != "connected" {
                        onEvent?()
                    }
                }
            }
        } catch {
            connected = false
        }
        if !Task.isCancelled {
            try? await Task.sleep(nanoseconds: 2_000_000_000)
            await listen()
        }
    }
}
