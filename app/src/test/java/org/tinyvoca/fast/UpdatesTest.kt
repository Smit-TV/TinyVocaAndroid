package org.tinyvoca.fast

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test

class UpdatesTest {
    private val page = "https://github.com/Smit-TV/TinyVocaAndroid/releases/tag/"
    private fun of(address: String?, current: String) = Updates.release(address, current) { throw java.io.IOException() }

    @Test
    fun versionsAreComparedByNumbers() {
        for ((a, b) in listOf("1.7.1" to "1.7.0", "1.10.0" to "1.9.2", "2.0" to "1.99.99", "1.7.0.1" to "1.7")) {
            assertTrue("$a > $b", Updates.newer(a, b))
            assertFalse("$b > $a", Updates.newer(b, a))
        }
        for ((a, b) in listOf("1.7" to "1.7.0", "1.7.0" to "1.7.0")) assertFalse(Updates.newer(a, b) || Updates.newer(b, a))
    }

    @Test
    fun onlyTheAppsOwnReleasesCount() {
        assertEquals(Update("1.7.1", page + "v1.7.1"), of(page + "v1.7.1", "1.7.0"))
        assertEquals(Update("1.8", page + "v1.8-fix"), of(page + "v1.8-fix", "1.7.0"))
        assertNull(of(page + "v1.7.0", "1.7.0"))
        for (other in listOf(null, "https://example.com/releases/tag/v9.0", page.replace("Fast", "") + "news", "https://github.com/login", page + "v9.0/../../x")) {
            assertThrows(java.io.IOException::class.java) { of(other, "1.7.0") }
        }
    }
}
