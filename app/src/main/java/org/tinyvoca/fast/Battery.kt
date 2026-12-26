package org.tinyvoca.fast

import android.annotation.SuppressLint
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.os.PowerManager
import android.provider.Settings

/** Unrestricted battery use: without it Android may slow the speech engine down or end it in the background. */
object Battery {
    private fun answers(context: Context) = context.getSharedPreferences("battery", Context.MODE_PRIVATE)

    fun unrestricted(context: Context): Boolean =
        (context.getSystemService(Context.POWER_SERVICE) as PowerManager).isIgnoringBatteryOptimizations(context.packageName)

    /** Did the user answer already? Then the question does not come again: the switch in the settings is always there. */
    fun answered(context: Context): Boolean = answers(context).getBoolean("answered", false)

    internal fun setAnswered(context: Context) = answers(context).edit().putBoolean("answered", true).apply()

    /**
     * Ask the user, if there is something to ask. Android 10 and later may not let a service open a window, and does not
     * say so: the question then comes when the service starts again or the app is opened.
     */
    fun ask(context: Context) {
        if (BatteryQuestion.open || unrestricted(context) || answered(context)) return
        runCatching { context.startActivity(Intent(context, BatteryQuestion::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) }
            .onFailure { Logs.problem("Could not ask for unrestricted battery use", it) }
    }

    @SuppressLint("BatteryLife")
    fun question(context: Context) = Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS, Uri.parse("package:${context.packageName}"))
}

/** Shows Android's own question about battery use, and notes that it was answered. */
class BatteryQuestion : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        open = true
        if (savedInstanceState != null) return  // the question is on the screen
        if (Battery.unrestricted(this) || Battery.answered(this)) return finish()
        try {
            @Suppress("DEPRECATION") startActivityForResult(Battery.question(this), 1)
        } catch (e: Exception) {
            Logs.problem("This phone has no question about battery use", e)
            Battery.setAnswered(this)
            finish()
        }
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        Logs.info("Asked for unrestricted battery use: ${if (Battery.unrestricted(this)) "allowed" else "not allowed"}")
        Battery.setAnswered(this)
        finish()
    }

    override fun onDestroy() {
        open = false
        super.onDestroy()
    }

    companion object {
        /** The question is on the screen. Asked again, Android would close it, and that would count as an answer. */
        @Volatile var open = false
            private set
    }

    /** Another window covered the question before it was answered (the question itself is seen through): it comes again next time. */
    override fun onStop() {
        super.onStop()
        if (!isChangingConfigurations && !isFinishing) finishAndRemoveTask()
    }
}
