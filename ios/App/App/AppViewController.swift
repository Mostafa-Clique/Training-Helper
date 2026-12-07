// Registers the app's own Steps plugin with Capacitor. CapacitorView.swift creates this
// view controller instead of a plain CAPBridgeViewController.
import UIKit
import Capacitor

class AppViewController: CAPBridgeViewController {
    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(StepsPlugin())
    }
}
