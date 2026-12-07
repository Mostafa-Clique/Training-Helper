// Training Helper "Steps" plugin for Android: reads daily step totals from Health Connect.
// Read only. The page calls it through Capacitor.nativePromise('Steps', method, options); see docs/STEPS.md.
package app.traininghelper.plan

import android.content.Intent
import android.net.Uri
import androidx.activity.result.ActivityResult
import androidx.health.connect.client.HealthConnectClient
import androidx.health.connect.client.PermissionController
import androidx.health.connect.client.permission.HealthPermission
import androidx.health.connect.client.records.StepsRecord
import androidx.health.connect.client.request.AggregateGroupByPeriodRequest
import androidx.health.connect.client.time.TimeRangeFilter
import com.getcapacitor.JSArray
import com.getcapacitor.JSObject
import com.getcapacitor.Plugin
import com.getcapacitor.PluginCall
import com.getcapacitor.PluginMethod
import com.getcapacitor.annotation.ActivityCallback
import com.getcapacitor.annotation.CapacitorPlugin
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import java.time.LocalDate
import java.time.Period

@CapacitorPlugin(name = "Steps")
class StepsPlugin : Plugin() {
    private val provider = "com.google.android.apps.healthdata"
    private val permissions = setOf(HealthPermission.getReadPermission(StepsRecord::class))
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)

    private fun client(): HealthConnectClient? =
        if (HealthConnectClient.getSdkStatus(context, provider) == HealthConnectClient.SDK_AVAILABLE)
            HealthConnectClient.getOrCreate(context) else null

    /** { available, source: "health-connect" } or { available: false, reason: "not-installed" | "update-required" | "unsupported" }. */
    @PluginMethod
    fun available(call: PluginCall) {
        val out = JSObject()
        when (HealthConnectClient.getSdkStatus(context, provider)) {
            HealthConnectClient.SDK_AVAILABLE -> { out.put("available", true); out.put("source", "health-connect") }
            HealthConnectClient.SDK_UNAVAILABLE_PROVIDER_UPDATE_REQUIRED -> { out.put("available", false); out.put("reason", "update-required") }
            else -> {
                out.put("available", false)
                out.put("reason", if (android.os.Build.VERSION.SDK_INT >= 28) "not-installed" else "unsupported")
            }
        }
        call.resolve(out)
    }

    /** Shows Health Connect's permission screen for reading steps. Resolves { granted }. */
    @PluginMethod
    fun request(call: PluginCall) {
        val hc = client() ?: run { call.resolve(JSObject().put("granted", false)); return }
        scope.launch {
            try {
                if (hc.permissionController.getGrantedPermissions().containsAll(permissions)) {
                    call.resolve(JSObject().put("granted", true))
                } else {
                    val intent = PermissionController.createRequestPermissionResultContract().createIntent(context, permissions)
                    startActivityForResult(call, intent, "onPermissionResult")
                }
            } catch (e: Exception) { call.reject(e.message ?: "permission check failed") }
        }
    }

    @ActivityCallback
    private fun onPermissionResult(call: PluginCall?, result: ActivityResult) {
        if (call == null) return
        val hc = client() ?: run { call.resolve(JSObject().put("granted", false)); return }
        scope.launch {
            try {
                call.resolve(JSObject().put("granted", hc.permissionController.getGrantedPermissions().containsAll(permissions)))
            } catch (e: Exception) { call.reject(e.message ?: "permission check failed") }
        }
    }

    /**
     * daily({ from: "YYYY-MM-DD", to: "YYYY-MM-DD" }) -> { days: [{ date, steps }] }, one entry per local calendar day.
     * Health Connect's aggregate removes overlap between apps that record steps (for example phone and watch).
     * Without the history permission it returns data from up to 30 days before access was first allowed.
     */
    @PluginMethod
    fun daily(call: PluginCall) {
        val hc = client() ?: run { call.reject("Health Connect is not available"); return }
        val from: LocalDate
        val to: LocalDate
        try {
            from = LocalDate.parse(call.getString("from"))
            to = LocalDate.parse(call.getString("to"))
        } catch (e: Exception) { call.reject("from and to must be YYYY-MM-DD"); return }
        scope.launch {
            try {
                if (!hc.permissionController.getGrantedPermissions().containsAll(permissions)) {
                    call.reject("step access not allowed"); return@launch
                }
                val rows = hc.aggregateGroupByPeriod(
                    AggregateGroupByPeriodRequest(
                        metrics = setOf(StepsRecord.COUNT_TOTAL),
                        timeRangeFilter = TimeRangeFilter.between(from.atStartOfDay(), to.plusDays(1).atStartOfDay()),
                        timeRangeSlicer = Period.ofDays(1)))
                val days = JSArray()
                for (row in rows) {
                    val n = row.result[StepsRecord.COUNT_TOTAL] ?: continue
                    days.put(JSObject().put("date", row.startTime.toLocalDate().toString()).put("steps", n.toInt()))
                }
                call.resolve(JSObject().put("days", days))
            } catch (e: Exception) { call.reject(e.message ?: "could not read steps") }
        }
    }

    /** Opens Health Connect's settings, or its Play Store page when it needs installing or updating. */
    @PluginMethod
    fun openSettings(call: PluginCall) {
        val intent = if (HealthConnectClient.getSdkStatus(context, provider) == HealthConnectClient.SDK_AVAILABLE)
            Intent(HealthConnectClient.ACTION_HEALTH_CONNECT_SETTINGS)
        else
            Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=$provider&url=healthconnect%3A%2F%2Fonboarding"))
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        try { context.startActivity(intent); call.resolve() } catch (e: Exception) { call.reject("could not open Health Connect") }
    }
}
