package org.tinyvoca.fast

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** A stop that arrives late must not drop the phrase after the one it was meant for. */
class StopsTest {
    @Test
    fun lateStopOfTheLastPhraseDoesNotStopTheNext() {
        val stops = Stops()
        val next = stops.phrase { true }   // Android still takes its sound
        stops.ask()
        assertFalse(next.isStopped())
        assertFalse(next.isStopped())
    }

    @Test
    fun aStopOfThisPhraseStopsIt() {
        var takes = true
        val stops = Stops()
        val phrase = stops.phrase { takes }
        assertFalse(phrase.isStopped())
        takes = false
        stops.ask()
        assertTrue(phrase.isStopped())
        takes = true
        assertTrue(phrase.isStopped())     // for good
        assertFalse(stops.phrase { true }.isStopped())
    }

    @Test
    fun aRefusedPieceOfSoundStopsThePhrase() {
        val phrase = Stops().phrase { true }
        phrase.stop()
        assertTrue(phrase.isStopped())
    }

    @Test
    fun aStopEndsTheWorkUnderWayAndNoOther() {
        val stops = Stops()
        stops.ask()                        // nothing is under way
        var ended = 0
        val first = stops.interrupt.begin { ended++ }
        assertFalse(first.interrupted)
        stops.ask()
        assertTrue(first.interrupted)
        stops.interrupt.end(first)
        stops.ask()
        assertTrue(ended == 1)
        val second = stops.interrupt.begin { ended++ }
        stops.interrupt.end(first)         // late: the second is still under way
        stops.ask()
        assertTrue(second.interrupted && ended == 2)
    }
}
