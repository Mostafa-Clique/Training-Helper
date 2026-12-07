import SwiftUI
import Capacitor

public struct CapacitorView: UIViewControllerRepresentable {
    public func makeUIViewController(context: Context) -> CAPBridgeViewController {
        AppViewController()   // registers the app's own Steps plugin (StepsPlugin.swift)
    }

    public func updateUIViewController(_ vc: CAPBridgeViewController, context: Context) {}
}
