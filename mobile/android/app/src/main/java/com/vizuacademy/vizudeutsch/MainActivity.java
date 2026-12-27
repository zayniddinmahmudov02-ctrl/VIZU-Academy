package com.vizuacademy.vizudeutsch;

import android.app.DownloadManager;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.webkit.CookieManager;
import android.webkit.URLUtil;
import android.webkit.WebView;
import android.widget.Toast;

import com.getcapacitor.BridgeActivity;

import java.util.regex.Pattern;

/**
 * VIZU-DEUTSCH Android shell (package com.vizuacademy.vizudeutsch). The UI is the live site (capacitor.config.json server.url); Capacitor keeps
 * vizu-deutsch.com inside the app and opens other hosts in the system browser, and handles the back button,
 * the file chooser (gallery / camera) and the microphone permission for getUserMedia.
 *
 * Added here: a WebView download listener. A plain WebView silently ignores downloads, so an https download
 * (e.g. the APK update from /downloads/android/latest.apk) goes to the system DownloadManager: it shows the
 * usual download notification, and the user installs the APK with the normal Android package installer
 * (never silently). Not ACTION_VIEW: the App Link filter would route vizu-deutsch.com URLs back into this app.
 */
public class MainActivity extends BridgeActivity {
    /**
     * Google Play build (-PvizuStore=play): add the "VIZU-Play" user-agent marker the website checks to hide the APK
     * update prompt. Idempotent; also called from onStart / onResume because the bridge may rewrite the user agent.
     */
    private void markPlayBuild() {
        if (!"play".equals(getString(R.string.vizu_store)) || getBridge() == null || getBridge().getWebView() == null) {
            return;
        }
        android.webkit.WebSettings settings = getBridge().getWebView().getSettings();
        String ua = settings.getUserAgentString();
        if (ua != null && !ua.contains("VIZU-Play")) {
            settings.setUserAgentString(ua + " VIZU-Play");
        }
    }

    /** Pages a tapped study reminder may open (the activity is exported: nothing else is accepted from an intent). */
    private static final Pattern REMINDER_PAGE = Pattern.compile("^/(erinnerung/(kurs|wortschatz|media)|settings#eslatmalar)$");

    private void openReminder(Intent intent) {
        if (intent == null || getBridge() == null || (intent.getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) != 0) {
            return;
        }
        String path = intent.getStringExtra(ReminderScheduler.EXTRA_PATH);
        if (path == null || !REMINDER_PAGE.matcher(path).matches()) {
            return;
        }
        intent.removeExtra(ReminderScheduler.EXTRA_PATH);
        String site = getBridge().getServerUrl();
        if (site != null) {
            getBridge().getWebView().loadUrl(site.replaceAll("/+$", "") + path);
        }
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        openReminder(intent);
    }

    @Override
    public void onStart() {
        super.onStart();
        markPlayBuild();
    }

    @Override
    public void onResume() {
        super.onResume();
        markPlayBuild();
    }

    @Override
    public void onCreate(Bundle savedInstanceState) {
        // app plugins (before super.onCreate, which creates the bridge and loads the site):
        // VizuSession = login session in Keystore-encrypted storage, VizuMedia = lock-screen music controls,
        // VizuReminders = the daily study reminders scheduled on the phone
        registerPlugin(SecureSessionPlugin.class);
        registerPlugin(MediaSessionPlugin.class);
        registerPlugin(RemindersPlugin.class);
        super.onCreate(savedInstanceState);
        WebView webView = getBridge().getWebView();
        markPlayBuild();
        openReminder(getIntent());
        webView.setDownloadListener((url, userAgent, contentDisposition, mimeType, contentLength) -> {
            if (url == null || !url.startsWith("https://")) {
                return; // blob:/data: downloads are handled by the page itself; no plain http
            }
            try {
                String name = URLUtil.guessFileName(url, contentDisposition, mimeType);
                DownloadManager.Request request = new DownloadManager.Request(Uri.parse(url))
                        .setMimeType(mimeType)
                        .addRequestHeader("User-Agent", userAgent)
                        .setTitle(name)
                        .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    request.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, name);
                } else {
                    // Android 7–9: public Downloads would need a storage permission; the app folder needs none.
                    request.setDestinationInExternalFilesDir(this, Environment.DIRECTORY_DOWNLOADS, name);
                }
                String cookies = CookieManager.getInstance().getCookie(url);
                if (cookies != null) {
                    request.addRequestHeader("Cookie", cookies);
                }
                DownloadManager dm = (DownloadManager) getSystemService(Context.DOWNLOAD_SERVICE);
                dm.enqueue(request);
                Toast.makeText(this, "Download gestartet · Yuklab olish boshlandi", Toast.LENGTH_SHORT).show();
            } catch (RuntimeException e) {
                Toast.makeText(this, "Download fehlgeschlagen · Yuklab bo'lmadi", Toast.LENGTH_LONG).show();
            }
        });
    }
}
