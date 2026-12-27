package com.vizuacademy.vizudeutsch;

import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.provider.Settings;

import androidx.core.app.NotificationManagerCompat;

import com.getcapacitor.JSObject;
import com.getcapacitor.PermissionState;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;

/**
 * The website's study reminders on the phone (the WebView has no Web Push): ask for the notification permission
 * (Android 13+), take over the plan, show a test message. The work itself is in ReminderScheduler.
 */
@CapacitorPlugin(name = "VizuReminders", permissions = {@Permission(alias = "notifications", strings = {"android.permission.POST_NOTIFICATIONS"})})
public class RemindersPlugin extends Plugin {

    @PluginMethod
    public void status(PluginCall call) {
        answer(call);
    }

    @PluginMethod
    public void requestAccess(PluginCall call) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU && getPermissionState("notifications") != PermissionState.GRANTED) {
            requestPermissionForAlias("notifications", call, "afterAccess");
            return;
        }
        answer(call);
    }

    @PermissionCallback
    private void afterAccess(PluginCall call) {
        answer(call);
    }

    @PluginMethod
    public void configure(PluginCall call) {
        ReminderScheduler.save(getContext(), call.getData());
        call.resolve();
    }

    @PluginMethod
    public void test(PluginCall call) {
        if (!NotificationManagerCompat.from(getContext()).areNotificationsEnabled()) {
            call.reject("NOTIFICATIONS_DISABLED");
            return;
        }
        ReminderScheduler.show(getContext(), "kurs", call.getString("title", "VIZU-DEUTSCH"), call.getString("body", ""),
                "/settings#eslatmalar", ReminderScheduler.TEST_ID);
        call.resolve();
    }

    @PluginMethod
    public void openSettings(PluginCall call) {
        Intent intent = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
                ? new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, getContext().getPackageName())
                : new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getContext().getPackageName()));
        getActivity().startActivity(intent);
        call.resolve();
    }

    private void answer(PluginCall call) {
        String permission = "granted";
        if (!NotificationManagerCompat.from(getContext()).areNotificationsEnabled()) {
            PermissionState state = Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU ? getPermissionState("notifications") : PermissionState.DENIED;
            permission = state == PermissionState.PROMPT || state == PermissionState.PROMPT_WITH_RATIONALE ? "prompt" : "denied";
        }
        JSObject result = new JSObject();
        result.put("permission", permission);
        call.resolve(result);
    }
}
