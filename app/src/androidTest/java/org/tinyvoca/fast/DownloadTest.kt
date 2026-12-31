package org.tinyvoca.fast

import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import java.io.File
import java.io.IOException
import java.net.InetAddress
import java.net.ServerSocket
import kotlin.coroutines.cancellation.CancellationException

/** Downloads voices as the app does, from where the catalog says they are. Only when asked: -e packages ta-indic,ku-badini */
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

    /** The server accepts the connection and says nothing more: Cancel must not wait until the network gives up. */
    @Test
    fun aStuckDownloadIsCancelled() {
        val store = App.of(InstrumentationRegistry.getInstrumentation().targetContext).store
        val folder = File(InstrumentationRegistry.getInstrumentation().targetContext.cacheDir, "stuck").apply { mkdirs() }
        ServerSocket(0, 5, InetAddress.getByName("127.0.0.1")).use { server ->
            val start = System.currentTimeMillis()
            val file = PackageFile("a", "a", 10, "0")
            assertThrows(CancellationException::class.java) {
                store.download("https://127.0.0.1:${server.localPort}/a", File(folder, "a"), file, 0, 10, { _, _ -> }, { System.currentTimeMillis() - start > 1000 })
            }
            assertTrue("took ${System.currentTimeMillis() - start} ms", System.currentTimeMillis() - start < 3000)
        }
        assertTrue(folder.listFiles().isNullOrEmpty())
    }

    /** A file larger than the catalog says is not read to its end. */
    @Test
    fun aLargerFileIsRefused() {
        assumeTrue(InstrumentationRegistry.getArguments().getString("packages") != null)  // needs the internet
        val app = App.of(InstrumentationRegistry.getInstrumentation().targetContext)
        val p = app.catalog.packages.getValue("en-phonemizer").files.maxBy { it.size }
        val url = if (p.src.startsWith("https://")) p.src else app.catalog.packages.getValue("en-phonemizer").let { "https://huggingface.co/${it.repo}/resolve/${it.rev}/${p.src}" }
        var most = 0L
        assertThrows(IOException::class.java) {
            app.store.download(url, File(app.cacheDir, "larger"), p.copy(size = 1000), 0, 1000, { done, _ -> most = maxOf(most, done) }, { false })
        }
        assertTrue("$most", most <= 1000)
    }
}
