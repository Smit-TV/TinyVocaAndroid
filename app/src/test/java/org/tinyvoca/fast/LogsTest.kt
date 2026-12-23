package org.tinyvoca.fast

import java.io.File
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

/** The logs can be shared: they stay small, and hold neither what was read nor the names of imported voices. */
class LogsTest {
    @get:Rule val folder = TemporaryFolder()

    private class PyException(message: String) : RuntimeException(message)

    @Test
    fun theTextOfAPhraseStaysOut() {
        val e = IllegalStateException("cannot read \"my secret\"", PyException("KeyError: 'my secret'"))
        val said = Logs.describe(e, message = false)
        assertFalse(said, "secret" in said)
        assertTrue(said, "IllegalStateException" in said && "PyException KeyError" in said && "LogsTest" in said)
        assertFalse("secret" in Logs.describe(PyException("my secret text: more"), message = false))
        assertTrue("no space left" in Logs.describe(java.io.IOException("no space left"), message = true))
    }

    @Test
    fun namesOfImportedVoicesStayOut() =
        assertEquals("Loaded imported voice on cpu, en-tinyvoca", Logs.withoutNames("Loaded imported-anna-1f2e on cpu, en-tinyvoca"))

    @Test
    fun entriesKeepTheirOrderAndLines() {
        val log = LogFile(folder.root)
        assertEquals(emptyList<String>(), log.entries())
        log.add("2026-01-01 10:00:00.000 one\n    at a\n    at b")
        log.add("2026-01-01 10:00:01.000 two")
        assertEquals(listOf("2026-01-01 10:00:00.000 one\n    at a\n    at b", "2026-01-01 10:00:01.000 two"), log.entries())
        log.clear()
        assertEquals(emptyList<String>(), log.entries())
    }

    @Test
    fun theLogStaysSmallAndKeepsTheNewest() {
        val log = LogFile(File(folder.root, "logs"), most = 1000)
        for (i in 1..500) log.add("2026-01-01 10:00:00.000 entry $i")
        assertTrue(File(folder.root, "logs").listFiles()!!.sumOf { it.length() } < 2200)
        assertTrue(log.entries().last().endsWith("entry 500"))
        assertTrue(log.entries().size > 20)
    }
}
