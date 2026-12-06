package es.chalkin.sense.domain

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class ForceMetricsTest {
    @Test
    fun `sin superar el umbral no hay pull`() {
        val metrics = ForceMetrics()
        var snapshot = metrics.get()
        repeat(10) { i ->
            snapshot = metrics.addSample(i * 10L, 0.5)
        }
        assertFalse(snapshot.active)
        assertEquals(0.0, snapshot.tutS, 1e-9)
        assertEquals(0.5, snapshot.peakKg, 1e-9)
    }

    @Test
    fun `deteccion de pull por umbral y TUT`() {
        val metrics = ForceMetrics()
        var snapshot = metrics.addSample(0, PULL_THRESHOLD_KG + 0.1)
        assertTrue(snapshot.active)
        snapshot = metrics.addSample(100, PULL_THRESHOLD_KG + 0.1)
        assertEquals(0.1, snapshot.tutS, 1e-9)
    }

    @Test
    fun `peak es el maximo de la ventana`() {
        val metrics = ForceMetrics()
        metrics.addSample(0, 1.0)
        metrics.addSample(10, 25.0)
        val snapshot = metrics.addSample(20, 2.0)
        assertEquals(25.0, snapshot.peakKg, 1e-9)
    }

    @Test
    fun `media de la ventana`() {
        val metrics = ForceMetrics()
        metrics.addSample(0, 2.0)
        metrics.addSample(10, 4.0)
        val snapshot = metrics.addSample(20, 6.0)
        assertEquals(4.0, snapshot.meanKg, 1e-9)
    }

    @Test
    fun `RFD se mide solo en los primeros 200 ms`() {
        val metrics = ForceMetrics()
        var snapshot = metrics.get()
        for (t in 0..200 step 10) {
            snapshot = metrics.addSample(t.toLong(), 3.0 + (t / 10) * 0.1)
        }
        assertEquals(10.0, snapshot.rfdKgS, 1e-6)

        snapshot = metrics.addSample(500, 40.0)
        assertEquals(10.0, snapshot.rfdKgS, 1e-6)
    }

    @Test
    fun `pullEnd al bajar de 1 kg y reinicio de la actividad`() {
        val metrics = ForceMetrics()
        metrics.addSample(0, 3.0)
        metrics.addSample(100, 10.0)
        val snapshot = metrics.addSample(200, 0.5)

        val pull = snapshot.pullEnded
        requireNotNull(pull)
        assertEquals(0.1, pull.tutS, 1e-9)
        assertEquals(0.2, pull.durationS, 1e-9)
        assertEquals(10.0, pull.peakKg, 1e-9)
        assertEquals((3.0 + 10.0) / 2.0, pull.meanKg, 1e-9)
        assertFalse(snapshot.active)
        assertEquals(0.0, snapshot.tutS, 1e-9)
    }

    @Test
    fun `reinicio de timestamp limpia la ventana`() {
        val metrics = ForceMetrics()
        metrics.addSample(1000, 5.0)
        metrics.addSample(1010, 5.0)
        assertEquals(2, metrics.samples().size)
        val snapshot = metrics.addSample(0, 5.0)
        assertEquals(1, metrics.samples().size)
        assertEquals(1, snapshot.sampleCount)
    }

    @Test
    fun `la ventana de 6 s descarta muestras antiguas`() {
        val metrics = ForceMetrics()
        var t = 0L
        while (t <= 7000) {
            metrics.addSample(t, 1.0)
            t += 100
        }
        val snapshot = metrics.get()
        assertTrue(snapshot.durationS <= WINDOW_MS / 1000.0 + 0.11)
    }

    @Test
    fun `lostPackets se acumula`() {
        val metrics = ForceMetrics()
        metrics.addSample(0, 1.0)
        metrics.addLostPackets(3)
        metrics.addLostPackets(2)
        assertEquals(5, metrics.get().lostPackets)
    }

    @Test
    fun `rateHz mide la tasa efectiva de la ventana`() {
        val metrics = ForceMetrics()
        for (i in 0..100) metrics.addSample(i * 10L, 1.0)
        assertEquals(100.0, metrics.get().rateHz, 1.0)
    }

    @Test
    fun `rateHz es 0 con una sola muestra`() {
        val metrics = ForceMetrics()
        metrics.addSample(0, 1.0)
        assertEquals(0.0, metrics.get().rateHz, 1e-9)
    }

    @Test
    fun `reset limpia el estado`() {
        val metrics = ForceMetrics()
        metrics.addSample(0, 10.0)
        metrics.addLostPackets(4)
        metrics.reset()
        val snapshot = metrics.get()
        assertEquals(0, snapshot.sampleCount)
        assertEquals(0, snapshot.lostPackets)
        assertFalse(snapshot.active)
        assertNull(snapshot.pullEnded)
    }
}
