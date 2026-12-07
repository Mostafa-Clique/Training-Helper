# Daily step counting in the phone app

Scope and design for reading the person's daily steps, with their consent, in a Training Helper phone app. Added 7 December 2026.

## Why the website cannot do this

Training Helper is a web page, also when it is added to the home screen. Browsers give a page no access to Apple Health or Health Connect and no way to run in the background, so a page can only count steps from the motion sensor while it is open on screen. That is not a daily count. The plan's step targets (7,000, then 8,500, then 10,000 a day) need the real daily total.

Both phone systems already count steps all day: the iPhone (and Apple Watch) into Apple Health, and Android phones and watches into Health Connect. An app that the person allows can read those daily totals. So the work is to ship the same page inside a thin native app that asks for permission and reads the totals.

## In scope

1. **A phone app shell** for iPhone and Android, built with Capacitor. It shows the same `site/` page, so the plan, day pages, records and dashboard are identical to the website.
2. **Consent first.** Nothing is read until the person says yes twice: once on the app's own question ("Count your steps automatically?", shown on first launch, or the "Allow step count" button under Dashboard → Steps from your phone), and once on the system permission screen (Apple Health or Health Connect). "Not now" is remembered and the question is not shown again; the dashboard button stays available.
3. **Read only, steps only.** The app asks for one permission: read step count. It never writes to Health and never reads anything else.
4. **Daily totals.** When the app opens or comes back to the front, it reads the daily totals for the last 90 days (local calendar days). Both systems de-duplicate phone and watch steps, so the numbers match the Health app.
5. **Where the numbers go.**
   - Each recorded day's steps are filled from the phone total for that date.
   - A number the person typed is never overwritten. A day filled from the phone is marked `stepsSrc: "phone"` and keeps updating as the day's total grows; typing a different number marks it `"hand"`.
   - The "Record this day" form fills an empty steps box with that date's total and shows "{n} from Apple Health" under it.
   - The dashboard card lists the last 7 days and has Read steps now, Manage access and Stop reading steps.
   - The existing "Average daily steps" chart needs no change: it already averages each day's steps.
6. **Stop.** "Stop reading steps" turns reading off and clears the stored daily totals. Numbers already saved on days stay. The card says to remove access in Apple Health or Health Connect too, and "Manage access" opens it.
7. **Website fallback.** On the website the card explains that daily steps come from the phone app, and steps are typed by hand as before. No prompt is shown.
8. **Privacy page** at `site/privacy.html`, linked from Health Connect's permission screen and needed for both stores.

## Out of scope (for now)

- Counting steps from the motion sensor while the page is open.
- Background refresh or notifications; totals update when the app is opened.
- Writing workouts back to Apple Health or Health Connect.
- Other health data (heart rate, active energy, weight). Weight could follow the same pattern later.
- Syncing steps between devices; they stay in that phone's storage, and in backup files.
- Reading more than 30 days before access was first allowed on Android (needs Health Connect's extra history permission).

## How it is built

| Part | Where |
|---|---|
| Page logic (consent, reading, filling days, card, first-launch question) | `src/index.src.html`, the `phone` module next to the backup code |
| Translations of the new text | `src/i18n/ar.json`, `fr.json`, `es.json` |
| iPhone step reader (HealthKit statistics query, one sum per day) | `ios/App/App/StepsPlugin.swift`, registered in `ios/App/App/AppViewController.swift`, which `CapacitorView.swift` creates |
| Android step reader (Health Connect aggregate by day) | `android/app/src/main/java/app/traininghelper/plan/StepsPlugin.kt`, registered in `MainActivity.java` next to it |
| Health Connect privacy link | `PrivacyPolicyActivity.kt` in the same Android folder, `site/privacy.html` |
| App shell config and generated projects | `package.json`, `capacitor.config.json`, `ios/`, `android/` (made by `npx cap add`, then edited as below) |
| Check with a fake native bridge | `tools/steps_check.py` |

The page talks to the app through `Capacitor.nativePromise('Steps', method, options)`, which Capacitor's native bridge provides inside the app. The page loads no Capacitor JavaScript, so the website stays free of outside code.

| Method | Returns |
|---|---|
| `available()` | `{available: true, source: "apple-health" \| "health-connect"}` or `{available: false, reason: "not-installed" \| "update-required" \| "unsupported"}` |
| `request()` | `{granted}` after the system permission screen. iOS never reveals whether reading was allowed; if it was refused, `daily` returns no days. |
| `daily({from, to})` | `{days: [{date: "YYYY-MM-DD", steps}]}` |
| `openSettings()` | Opens the Health app (iPhone) or Health Connect settings, or Health Connect's Play Store page when it needs installing. |

Settings stored on the phone under `m12.phone`: `on`, `asked` (time of the answer), `src`, `daily` (date → steps), `read` (time of the last read).

### Outside libraries

| Library | Licence | Used for |
|---|---|---|
| Capacitor 9 (`@capacitor/core`, `cli`, `ios`, `android`) by Ionic | MIT | The native app shell around `site/` |
| `androidx.health.connect:connect-client` 1.1.0 by Google | Apache 2.0 | Reading steps on Android |
| HealthKit | Part of iOS | Reading steps on iPhone |

No community health plugin is used; the step reader is the app's own code above.

### Platform settings

**iOS** (`ios/App/App`):
- `Info.plist`: `NSHealthShareUsageDescription` = "Training Helper reads your daily step count to fill in the steps on your training days. It does not read anything else."
- `App.entitlements`: `com.apple.developer.healthkit` = true, set as the target's entitlements file. In Xcode, Signing & Capabilities shows HealthKit once your team is picked.
- `CapacitorView.swift` creates `AppViewController` instead of `CAPBridgeViewController`.

**Android** (`android/app`):
- `AndroidManifest.xml`: `<uses-permission android:name="android.permission.health.READ_STEPS"/>`; a `<queries>` entry for package `com.google.android.apps.healthdata`; `PrivacyPolicyActivity` with an intent filter for `androidx.health.ACTION_SHOW_PERMISSIONS_RATIONALE`, and an `activity-alias` for `android.intent.action.VIEW_PERMISSION_USAGE` with category `android.intent.category.HEALTH_PERMISSIONS` (Android 14 and later).
- `build.gradle`: `implementation "androidx.health.connect:connect-client:1.1.0"`. Capacitor 9 needs minSdk 26 and compileSdk 37.

## Needs the owner

These steps need your accounts or a Mac, so they cannot be done from here:

1. **Pick the app ID** before the first store upload; it cannot change after. The placeholder is `app.traininghelper.plan`.
2. **Apple:** an Apple Developer Program membership (paid; HealthKit cannot be used with a free account), a Mac with Xcode 27, signing with your team, and an App Store Connect listing with the privacy answers (Health data, used for app functionality, not linked to identity, not used for tracking).
3. **Google:** a Play Console account, an upload key, and the Health apps declaration form in Play Console, which asks why the app reads steps. The answer: to show daily steps against the plan's step target.
4. **Test on real phones**, an iPhone and an Android phone with Health Connect, before submitting.

## Build

Not yet compiled: the build environment used for this change cannot download the Android SDK, and iOS needs a Mac. The first Android Studio and Xcode builds are the first real compile of the two step readers.

The app icons and splash screen are still Capacitor's defaults.

```
npm install                  # Capacitor packages (Node 24 or later)
npx cap sync                 # copies site/ into both apps
npx cap open ios             # Xcode: pick your team, run on a phone
npx cap open android         # Android Studio: run on a phone
```

After any change to the page: `python3 tools/make_page.py`, then `npx cap sync`.
