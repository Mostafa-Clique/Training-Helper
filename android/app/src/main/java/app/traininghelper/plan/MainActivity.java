package app.traininghelper.plan;

import android.os.Bundle;
import androidx.activity.EdgeToEdge;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        registerPlugin(StepsPlugin.class);   // the app's own step reader, before the bridge starts
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
    }
}
