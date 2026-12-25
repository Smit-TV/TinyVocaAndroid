package org.tinyvoca.fast

import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test

/** Downloads voices as the app does, from where the catalog says they are. Only when asked: -e packages ta-indic,ku-piper-neural */
class DownloadTest {
    @Test
    fun voicesAreDownloaded() {
        val packages = InstrumentationRegistry.getArguments().getString("packages")
        assumeTrue(packages != null)
        val store = App.of(InstrumentationRegistry.getInstrumentation().targetContext).store
        for (id in packages!!.split(',')) {
            var last = 0L to 0L
            store.install(id, { done, total -> last = done to total }, { false })
            assertTrue(id, store.isInstalled(id) && last.first == last.second)
        }
    }
}
