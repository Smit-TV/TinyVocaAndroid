package org.tinyvoca.fast

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.io.IOException

class VoiceListTest {
    private val assets = File("src/main/assets")
    private fun asset(name: String) = File(assets, name).readText()
    private val abilities = JSONObject(asset("abilities.json")).let { a -> a.keys().asSequence().associateWith { a.getInt(it) } }

    /** The app's own catalog as it is published: "version" first, as VoiceList.version needs it. */
    private fun published(change: (JSONObject) -> Unit = {}): String {
        val list = JSONObject(asset("catalog.json")).put("samples", JSONObject(asset("samples.json")))
        val number = list.getLong("version")
        change(list)
        list.remove("version")
        return "{\"version\":$number," + list.toString().drop(1)
    }

    private fun entry(hash: Char = 'a', vararg voices: String = arrayOf("v")) = JSONObject().put("repo", "a/b").put("rev", "1").put("language", "en").put("size", 5)
        .put("files", JSONArray().put(JSONObject().put("src", "model.onnx").put("dest", "model.onnx").put("size", 5).put("sha256", hash.toString().repeat(64))))
        .put("voices", JSONArray(voices.map { JSONArray(listOf(it, it, "male", 0)) }))

    @Test
    fun theAppsOwnListIsInOrder() {
        val list = VoiceList.checked(published())
        val packages = list.getJSONObject("packages")
        assertEquals(packages.keys().asSequence().toSet(), VoiceList.usable(packages, abilities) { JSONObject() }.keys)
        assertTrue(VoiceList.version(asset("catalog.json").take(200)) > 2026000000)
    }

    @Test
    fun aWrongListIsRefused() {
        fun file(list: JSONObject) = list.getJSONObject("packages").getJSONObject("x").getJSONArray("files").getJSONObject(0)
        val wrong = listOf<(JSONObject) -> Unit>(
            { it.put("format", 2) }, { it.put("packages", JSONObject()) }, { it.remove("samples") },
            { it.getJSONObject("packages").put("../x", entry()) }, { it.getJSONObject("packages").put("imported-x", entry()) },
            { file(it).put("dest", "../../databases/x") }, { file(it).put("dest", "/data/x") }, { file(it).put("dest", "a\\b") }, { file(it).put("dest", "") },
            { file(it).put("src", "http://example.com/x") }, { file(it).put("src", "file:///x") }, { file(it).put("src", "../x") },
            { file(it).put("sha256", "1234") }, { file(it).put("size", 0) }, { file(it).remove("sha256") },
            { it.getJSONObject("packages").put("x", entry(voices = arrayOf("a/b"))) }, { it.getJSONObject("packages").put("x", entry(voices = arrayOf())) },
            { it.getJSONObject("samples").put("base", "http://example.com/") },
        )
        VoiceList.checked(published { it.getJSONObject("packages").put("x", entry()) })
        for ((i, change) in wrong.withIndex()) {
            assertThrows("$i", IOException::class.java) { VoiceList.checked(published { it.getJSONObject("packages").put("x", entry()); change(it) }) }
        }
        for (text in listOf("", "404: Not Found", "[]", "{}", published().dropLast(100))) assertThrows(IOException::class.java) { VoiceList.checked(text) }
    }

    @Test
    fun onlyWhatTheAppCanReadIsShown() {
        val list = JSONObject()
            .put("old", entry()).put("new-language", entry().put("frontend", "fork:xx")).put("newer-reader", entry().put("frontend", "fork:th").put("needs", JSONObject().put("fork:th", 2)))
            .put("newer-engine", entry().put("needs", JSONObject().put("engine", 2))).put("unknown", entry().put("needs", JSONObject().put("what", 1)))
            .put("fine", entry().put("needs", JSONObject().put("engine", 1))).put("helped", entry().put("requires", JSONArray().put("newer-engine")))
            .put("twice", entry().put("requires", JSONArray().put("helped")))
        val can = mapOf("en" to 1, "fork:th" to 1, "engine" to 1)
        assertEquals(setOf("old", "fine"), VoiceList.usable(list, can) { JSONObject() }.keys)
        // the app's own entry stands in for the one that asks for more
        val own = JSONObject().put("newer-engine", entry('b')).put("not-published", entry())
        val all = VoiceList.usable(list, can) { own }
        assertEquals(setOf("old", "fine", "newer-engine", "helped", "twice"), all.keys)
        assertTrue(all["newer-engine"] === own.get("newer-engine"))
    }

    @Test
    fun anInstalledVoiceGoesOnWorking() {
        val stored = entry('a', "v", "w")
        assertTrue(VoiceList.mustKeep(stored, null))
        assertTrue(VoiceList.mustKeep(stored, entry('b', "v", "w")))
        assertTrue(VoiceList.mustKeep(stored, entry('a', "v")))
        assertTrue(VoiceList.mustKeep(stored, entry('a', "v", "w").put("requires", JSONArray().put("more"))))
        assertTrue(VoiceList.mustKeep(stored, entry('a', "v", "w").put("frontend", "fork:th")))
        assertFalse(VoiceList.mustKeep(stored, entry('a', "v", "w", "x").put("rev", "2").put("name", "Another").put("gain", 1.5)))
    }

    @Test fun dictionariesAreChecked() {
        val own = JSONObject(asset("dictionaries/index.json")).getJSONObject("dictionaries")
        fun list(change: (JSONObject) -> Unit = {}) = published { it.put("dictionaries", JSONObject(own.toString()).also(change)) }
        assertEquals(own.length(), VoiceList.checked(list()).getJSONObject("dictionaries").length())
        for ((key, wrong) in listOf("src" to "http://example.org/a.tvd", "sha256" to "12", "language" to "../en", "size" to 0, "name" to "")) {
            assertThrows(key, IOException::class.java) { VoiceList.checked(list { it.getJSONObject("en-mfa").put(key, wrong) }) }
        }
        assertThrows(IOException::class.java) { VoiceList.checked(list { it.put("../x", it.getJSONObject("en-mfa")) }) }
        assertTrue(VoiceList.fits(own.getJSONObject("en-mfa"), abilities))
        assertFalse(VoiceList.fits(JSONObject().put("needs", JSONObject().put("something new", 1)), abilities))
    }
}
