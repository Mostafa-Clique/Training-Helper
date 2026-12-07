// Health Connect opens this when someone taps "privacy policy" for Training Helper in its permission screens.
// It shows the published privacy page and closes.
package app.traininghelper.plan

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle

class PrivacyPolicyActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://mostafa-clique.github.io/Training-Helper/privacy.html")))
        finish()
    }
}
