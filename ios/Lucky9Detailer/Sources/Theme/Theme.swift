import SwiftUI

enum Theme {
    static let canvas = Color(red: 10 / 255, green: 10 / 255, blue: 10 / 255)
    static let surface = Color(red: 18 / 255, green: 18 / 255, blue: 18 / 255)
    static let hover = Color(red: 28 / 255, green: 28 / 255, blue: 28 / 255)
    static let ink = Color(red: 250 / 255, green: 250 / 255, blue: 250 / 255)
    static let mute = Color(red: 163 / 255, green: 163 / 255, blue: 163 / 255)
    static let faint = Color(red: 115 / 255, green: 115 / 255, blue: 115 / 255)
    static let earning = Color.white
    static let idle = Color(red: 163 / 255, green: 163 / 255, blue: 163 / 255)
    static let detailing = Color.white
    static let alert = Color(red: 230 / 255, green: 230 / 255, blue: 230 / 255)
    static let hairline = Color.white.opacity(0.09)
}

struct CardBackground: ViewModifier {
    func body(content: Content) -> some View {
        content
            .padding(14)
            .background(Theme.surface)
            .overlay(
                RoundedRectangle(cornerRadius: 10)
                    .stroke(Theme.hairline, lineWidth: 1)
            )
            .clipShape(RoundedRectangle(cornerRadius: 10))
    }
}

extension View {
    func luckyCard() -> some View {
        modifier(CardBackground())
    }
}
