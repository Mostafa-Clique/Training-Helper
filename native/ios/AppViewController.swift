// Registers the app's own Steps plugin with Capacitor. Main.storyboard uses this class
// (Custom Class: AppViewController, Module: App) instead of CAPBridgeViewController.
import UIKit
import Capacitor

class AppViewController: CAPBridgeViewController {
    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(StepsPlugin())
    }
}
