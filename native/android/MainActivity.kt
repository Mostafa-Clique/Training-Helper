package app.traininghelper.plan

import android.os.Bundle
import com.getcapacitor.BridgeActivity

class MainActivity : BridgeActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        registerPlugin(StepsPlugin::class.java)   // the app's own plugin, before the bridge starts
        super.onCreate(savedInstanceState)
    }
}
