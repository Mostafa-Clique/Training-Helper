// Training Helper "Steps" plugin for iPhone: reads daily step totals from Apple Health (HealthKit).
// Read only. The page calls it through Capacitor.nativePromise('Steps', method, options); see docs/STEPS.md.
import Foundation
import Capacitor
import HealthKit

@objc(StepsPlugin)
public class StepsPlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "StepsPlugin"
    public let jsName = "Steps"
    public let pluginMethods: [CAPPluginMethod] = [
        CAPPluginMethod(name: "available", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "request", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "daily", returnType: CAPPluginReturnPromise),
        CAPPluginMethod(name: "openSettings", returnType: CAPPluginReturnPromise)
    ]
    private let store = HKHealthStore()
    private let steps = HKQuantityType(.stepCount)

    /// { available, source: "apple-health" } or { available: false, reason: "unsupported" } (for example on iPad).
    @objc func available(_ call: CAPPluginCall) {
        if HKHealthStore.isHealthDataAvailable() {
            call.resolve(["available": true, "source": "apple-health"])
        } else {
            call.resolve(["available": false, "reason": "unsupported"])
        }
    }

    /// Shows Apple's Health permission sheet for step count, read only.
    /// iOS never tells an app whether reading was allowed, so `granted` means the person answered the sheet;
    /// if they said no, `daily` simply returns no steps.
    @objc func request(_ call: CAPPluginCall) {
        guard HKHealthStore.isHealthDataAvailable() else { call.resolve(["granted": false]); return }
        store.requestAuthorization(toShare: [], read: [steps]) { ok, error in
            if let error = error { call.reject(error.localizedDescription); return }
            call.resolve(["granted": ok])
        }
    }

    /// daily({ from: "YYYY-MM-DD", to: "YYYY-MM-DD" }) -> { days: [{ date, steps }] }, one entry per local calendar day.
    /// A statistics query sums the step samples and removes overlap between iPhone and Apple Watch, as the Health app does.
    @objc func daily(_ call: CAPPluginCall) {
        let cal = Calendar.current
        let fmt = DateFormatter()
        fmt.calendar = cal
        fmt.locale = Locale(identifier: "en_US_POSIX")
        fmt.timeZone = cal.timeZone
        fmt.dateFormat = "yyyy-MM-dd"
        guard let fromText = call.getString("from"), let toText = call.getString("to"),
              let from = fmt.date(from: fromText), let to = fmt.date(from: toText),
              let end = cal.date(byAdding: .day, value: 1, to: cal.startOfDay(for: to)) else {
            call.reject("from and to must be YYYY-MM-DD"); return
        }
        let start = cal.startOfDay(for: from)
        let query = HKStatisticsCollectionQuery(
            quantityType: steps,
            quantitySamplePredicate: HKQuery.predicateForSamples(withStart: start, end: end, options: .strictStartDate),
            options: .cumulativeSum,
            anchorDate: start,
            intervalComponents: DateComponents(day: 1))
        query.initialResultsHandler = { _, results, error in
            if let error = error { call.reject(error.localizedDescription); return }
            var days: [[String: Any]] = []
            results?.enumerateStatistics(from: start, to: end) { stat, _ in
                if let sum = stat.sumQuantity() {
                    days.append(["date": fmt.string(from: stat.startDate), "steps": Int(sum.doubleValue(for: .count()))])
                }
            }
            call.resolve(["days": days])
        }
        store.execute(query)
    }

    /// Opens the Health app, where Sharing > Apps > Training Helper turns access on or off.
    @objc func openSettings(_ call: CAPPluginCall) {
        DispatchQueue.main.async {
            if let url = URL(string: "x-apple-health://"), UIApplication.shared.canOpenURL(url) {
                UIApplication.shared.open(url)
            } else if let url = URL(string: UIApplication.openSettingsURLString) {
                UIApplication.shared.open(url)
            }
            call.resolve()
        }
    }
}
