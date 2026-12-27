package com.vizuacademy.vizudeutsch;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** A reminder alarm rang, or the alarms are gone (restart, app update, clock or zone changed) and are set again. */
public class ReminderReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        if (ReminderScheduler.ACTION_FIRE.equals(intent.getAction())) {
            ReminderScheduler.fire(context, intent.getStringExtra(ReminderScheduler.EXTRA_SLOT),
                    intent.getLongExtra(ReminderScheduler.EXTRA_AT, System.currentTimeMillis()));
        } else {
            ReminderScheduler.scheduleAll(context);
        }
    }
}
