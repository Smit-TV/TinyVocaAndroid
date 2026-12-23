package org.tinyvoca.fast

import android.content.Intent
import android.net.Uri
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class LogsOnPhoneTest {
    private val app = App.of(InstrumentationRegistry.getInstrumentation().targetContext)

    /** The shared file has the phone, the settings and the entries, and none of the text of a phrase that failed. */
    @Test
    fun theSharedFileIsComplete() {
        Logs.info("a test entry")
        Logs.problem("a test problem", IllegalStateException("the secret phrase"))
        val intent = Logs.share(app)
        @Suppress("DEPRECATION") val uri = intent.getParcelableExtra<Uri>(Intent.EXTRA_STREAM)!!
        val text = app.contentResolver.openInputStream(uri)!!.use { it.reader().readText() }
        for (part in listOf("Tiny Voca Fast ${BuildConfig.VERSION_NAME}", "Voices: ", "Started: version", "a test entry", "a test problem", "IllegalStateException"))
            assertTrue(part, part in text)
        assertFalse("secret" in text)
    }
}
