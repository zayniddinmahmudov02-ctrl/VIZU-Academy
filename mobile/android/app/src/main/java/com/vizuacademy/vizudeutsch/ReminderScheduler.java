package com.vizuacademy.vizudeutsch;

import android.app.AlarmManager;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.net.Uri;
import android.os.Build;

import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.Calendar;
import java.util.Date;
import java.util.Locale;
import java.util.Random;
import java.util.TimeZone;

/**
 * The daily study reminders on the phone. The website hands over the plan the server built (times, texts, pages); the phone
 * sets one alarm per time and shows the notification itself, so it arrives with the app closed and needs no push service.
 * The texts of a kind take turns, and one time of one day is shown once.
 */
final class ReminderScheduler {
    static final String ACTION_FIRE = "com.vizuacademy.vizudeutsch.REMINDER";
    static final String ACTION_OPEN = "com.vizuacademy.vizudeutsch.OPEN_REMINDER";
    static final String EXTRA_SLOT = "slot";
    static final String EXTRA_AT = "at";
    static final String EXTRA_PATH = "vizu_path";
    static final int TEST_ID = 4104;
    private static final String PREFS = "vizu_reminders";
    private static final String CHANNEL = "study_reminders";
    private static final String[] SLOTS = {"kurs_1", "wortschatz_1", "kurs_2", "wortschatz_2", "media_1"};
    /** A reminder the phone could not show for this long (switched off) is dropped. */
    private static final long TOO_LATE_MS = 4 * 60 * 60 * 1000L;
    /** The shortest window Android 12+ accepts without the exact-alarm permission. */
    private static final long WINDOW_MS = 10 * 60 * 1000L;
    /** Two alarms per time: see schedule(). */
    private static final String[] WAYS = {"window", "idle"};

    private ReminderScheduler() {}

    static void save(Context context, JSONObject plan) {
        prefs(context).edit().putString("plan", plan.toString()).apply();
        scheduleAll(context);
    }

    static void scheduleAll(Context context) {
        AlarmManager alarms = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
        for (String key : SLOTS) {
            for (String way : WAYS) {
                alarms.cancel(alarm(context, key, way, 0));
            }
        }
        JSONObject plan = plan(context);
        if (plan == null || !plan.optBoolean("enabled")) {
            return;
        }
        JSONArray slots = plan.optJSONArray("slots");
        for (int i = 0; slots != null && i < slots.length(); i++) {
            schedule(context, plan, slots.optJSONObject(i), System.currentTimeMillis());
        }
    }

    static void fire(Context context, String key, long due) {
        JSONObject plan = plan(context);
        JSONObject slot = plan == null || !plan.optBoolean("enabled") ? null : find(plan, key);
        if (slot == null) {
            return;
        }
        long now = System.currentTimeMillis();
        // tomorrow's alarm first: a problem while drawing must not end the series
        schedule(context, plan, slot, Math.max(now, due) + 60_000L);

        SimpleDateFormat format = new SimpleDateFormat("yyyy-MM-dd", Locale.US);
        format.setTimeZone(zone(plan.optString("timezone")));
        String day = format.format(new Date(due));
        SharedPreferences prefs = prefs(context);
        if (now - due > TOO_LATE_MS || day.equals(prefs.getString("fired_" + key, ""))) {
            return;
        }

        String kind = slot.optString("kind");
        JSONObject texts = plan.optJSONObject("texts") == null ? null : plan.optJSONObject("texts").optJSONObject(kind);
        JSONArray bodies = texts == null ? null : texts.optJSONArray("bodies");
        if (bodies == null || bodies.length() == 0) {
            return;
        }
        int last = prefs.getInt("last_" + kind, -1);
        int next = last < 0 ? new Random().nextInt(bodies.length()) : (last + 1) % bodies.length();
        prefs.edit().putString("fired_" + key, day).putInt("last_" + kind, next).apply();
        show(context, kind, texts.optString("title", "VIZU-DEUTSCH"), bodies.optString(next), slot.optString("url"), idOf(kind));
    }

    static void show(Context context, String kind, String title, String body, String path, int id) {
        NotificationManagerCompat manager = NotificationManagerCompat.from(context);
        if (!manager.areNotificationsEnabled()) {
            return;
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel channel = new NotificationChannel(CHANNEL, "Lern-Erinnerungen · Dars eslatmalari", NotificationManager.IMPORTANCE_DEFAULT);
            context.getSystemService(NotificationManager.class).createNotificationChannel(channel);
        }
        Intent open = new Intent(context, MainActivity.class)
                .setAction(ACTION_OPEN)
                .putExtra(EXTRA_PATH, path)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent tap = PendingIntent.getActivity(context, id, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

        int sticker = "wortschatz".equals(kind) ? R.drawable.reminder_wortschatz : "media".equals(kind) ? R.drawable.reminder_media : R.drawable.reminder_kurs;
        int picture = "wortschatz".equals(kind) ? R.drawable.reminder_wortschatz_big
                : "media".equals(kind) ? R.drawable.reminder_media_big : R.drawable.reminder_kurs_big;
        NotificationCompat.Builder builder = new NotificationCompat.Builder(context, CHANNEL)
                .setSmallIcon(R.drawable.ic_stat_reminder)
                .setColor(0xFF1F3A7A)
                .setContentTitle(title)
                .setContentText(body)
                .setLargeIcon(BitmapFactory.decodeResource(context.getResources(), sticker))
                .setStyle(new NotificationCompat.BigPictureStyle()
                        .bigPicture(BitmapFactory.decodeResource(context.getResources(), picture))
                        .bigLargeIcon((Bitmap) null)
                        .setSummaryText(body))
                .setContentIntent(tap)
                .setAutoCancel(true)
                .setCategory(NotificationCompat.CATEGORY_REMINDER)
                .setPriority(NotificationCompat.PRIORITY_DEFAULT);
        try {
            manager.notify(id, builder.build());
        } catch (SecurityException ignored) {
            // the permission was taken back between the check and now
        }
    }

    /** The next time "HH:mm" comes in the student's zone, strictly after `after`. */
    private static void schedule(Context context, JSONObject plan, JSONObject slot, long after) {
        if (slot == null) {
            return;
        }
        String[] parts = slot.optString("time").split(":");
        if (parts.length != 2) {
            return;
        }
        Calendar at = Calendar.getInstance(zone(plan.optString("timezone")));
        try {
            at.setTimeInMillis(after);
            at.set(Calendar.HOUR_OF_DAY, Integer.parseInt(parts[0]));
            at.set(Calendar.MINUTE, Integer.parseInt(parts[1]));
        } catch (NumberFormatException e) {
            return;
        }
        at.set(Calendar.SECOND, 0);
        at.set(Calendar.MILLISECOND, 0);
        if (at.getTimeInMillis() <= after) {
            at.add(Calendar.DAY_OF_MONTH, 1);
        }
        AlarmManager alarms = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
        // Inexact on purpose (no exact-alarm permission). The first alarm keeps the time within 10 minutes while the phone
        // is in use; the second also reaches a dozing phone, where Android may take up to an hour. fire() sets both anew
        // for tomorrow and shows one time of one day once, so only the earlier one of the two is seen.
        String key = slot.optString("key");
        long due = at.getTimeInMillis();
        alarms.setWindow(AlarmManager.RTC_WAKEUP, due, WINDOW_MS, alarm(context, key, "window", due));
        alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, due, alarm(context, key, "idle", due));
    }

    private static PendingIntent alarm(Context context, String key, String way, long at) {
        Intent intent = new Intent(context, ReminderReceiver.class)
                .setAction(ACTION_FIRE)
                .setData(Uri.parse("vizu://reminder/" + key + "/" + way))
                .putExtra(EXTRA_SLOT, key)
                .putExtra(EXTRA_AT, at);
        return PendingIntent.getBroadcast(context, 0, intent, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    private static TimeZone zone(String id) {
        TimeZone zone = TimeZone.getTimeZone(id);
        // an unknown id silently becomes GMT
        return "GMT".equals(zone.getID()) && !"GMT".equals(id) ? TimeZone.getTimeZone("Asia/Tashkent") : zone;
    }

    private static int idOf(String kind) {
        return "wortschatz".equals(kind) ? 4102 : "media".equals(kind) ? 4103 : 4101;
    }

    private static JSONObject find(JSONObject plan, String key) {
        JSONArray slots = plan.optJSONArray("slots");
        for (int i = 0; slots != null && i < slots.length(); i++) {
            JSONObject slot = slots.optJSONObject(i);
            if (slot != null && slot.optString("key").equals(key)) {
                return slot;
            }
        }
        return null;
    }

    private static JSONObject plan(Context context) {
        try {
            String raw = prefs(context).getString("plan", null);
            return raw == null ? null : new JSONObject(raw);
        } catch (JSONException e) {
            return null;
        }
    }

    private static SharedPreferences prefs(Context context) {
        return context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }
}
