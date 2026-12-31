package org.tinyvoca.fast

import androidx.test.platform.app.InstrumentationRegistry
import org.json.JSONArray
import org.json.JSONObject
import org.junit.After
import org.junit.Before
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.io.IOException

/** A downloaded voice list in the place of the app's own. Needs one installed voice that is not hidden. */
class VoiceListOnPhoneTest {
    private val context = InstrumentationRegistry.getInstrumentation().targetContext
    private val app = App.of(context)
    private val file = File(context.filesDir, "voices.json")
    private fun asset(name: String) = JSONObject(context.assets.open(name).use { it.reader().readText() })

    private fun list(number: Long, change: (JSONObject) -> Unit): String {
        val list = JSONObject().put("format", 1).put("version", number).put("packages", asset("catalog.json").getJSONObject("packages")).put("samples", asset("samples.json"))
        change(list.getJSONObject("packages"))
        return list.toString()
    }

    @Before @After  // a list that was downloaded would be newer than those of the tests
    fun back() {
        file.delete()
        app.catalog.reload()
        app.store.refresh()
    }

    /** Needs the network. */
    @Test
    fun aListIsDownloadedOnce() {
        val address = "https://raw.githubusercontent.com/Smit-TV/TinyVocaAndroid/main/app/src/main/assets/catalog.json"
        val (text, tag) = VoiceList.download(null, address)!!
        assertTrue(JSONObject(text).getJSONObject("packages").length() > 200)
        assertNotNull(tag)
        assertEquals(null, VoiceList.download(tag, address))
        assertEquals(null, VoiceList.download(null, address + "x"))
        assertThrows(IOException::class.java) { app.catalog.accept(text) }  // a catalog without samples is no list
        assertFalse(file.exists())
    }

    @Test
    fun listsAreTakenAndInstalledVoicesStay() {
        val own = asset("catalog.json").getLong("version")
        val before = app.catalog.packages.keys.toSet()
        val installed = app.store.installed.value
        val voice = installed.first { app.catalog.packages.getValue(it).let { p -> !p.hidden && !p.imported } }
        val speaker = app.catalog.packages.getValue(voice).speakers.first().id
        val copy = app.catalog.packages.values.first { !it.hidden && it.id !in installed }.id

        // new speakers appear, one of a front end that the app lacks does not
        val added = list(own + 1) { p ->
            p.put("new-voice", JSONObject(p.getJSONObject(copy).toString()).put("voices", JSONArray().put(JSONArray(listOf("new-voice", "New", "male", 0)))))
            p.put("too-new", JSONObject(p.getJSONObject(copy).toString()).put("frontend", "fork:xx").put("voices", JSONArray().put(JSONArray(listOf("too-new", "New", "male", 0)))))
        }
        assertEquals(1, app.catalog.accept(added))
        assertEquals(before + "new-voice", app.catalog.packages.keys.toSet())
        assertNotNull(app.catalog.samples)
        assertEquals(before + "new-voice", Catalog(context).packages.keys.toSet())  // after a restart
        assertEquals(0, app.catalog.accept(added))

        // a list that drops or changes an installed voice leaves it as it is
        for ((n, change) in listOf<(JSONObject) -> Unit>({ it.remove(voice) }, { p -> p.getJSONObject(voice).getJSONArray("files").getJSONObject(0).put("sha256", "0".repeat(64)) }).withIndex()) {
            app.catalog.accept(list(own + 2 + n, change))
            app.store.refresh()
            assertEquals(installed, app.store.installed.value)
            assertTrue(app.speech.installedSpeakers().any { it.id == speaker })
        }

        // a wrong one changes nothing, an older one neither
        assertThrows(IOException::class.java) { app.catalog.accept(list(own + 9) { it.put("../x", it.getJSONObject(copy)) }) }
        app.catalog.accept(list(own - 1) { it.remove(copy) })
        assertTrue(copy in app.catalog.packages)

        // a damaged file: the app's own list
        file.writeText(file.readText().dropLast(50))
        assertEquals(before, Catalog(context).packages.keys.toSet())
        assertFalse(file.exists())
    }
}
