package es.chalkin.sense.ble

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class SenseProtocolTest {
    @Test
    fun `trama valida con una muestra`() {
        val bytes = SenseProtocol.encodeForceFrame(
            seq = 7,
            samples = listOf(SenseProtocol.ForceSample(1234, 12.5)),
        )
        val frame = SenseProtocol.parseForceFrame(bytes)
        assertEquals(7, frame.seq)
        assertEquals(1, frame.samples.size)
        assertEquals(1234L, frame.samples[0].tsMs)
        assertEquals(12.5, frame.samples[0].kg, 1e-6)
    }

    @Test
    fun `trama valida con ocho muestras`() {
        val samples = (0 until SenseProtocol.SAMPLES_PER_BATCH).map {
            SenseProtocol.ForceSample(1000L + it * 10, it * 1.5)
        }
        val frame = SenseProtocol.parseForceFrame(
            SenseProtocol.encodeForceFrame(seq = 1, samples = samples),
        )
        assertEquals(SenseProtocol.SAMPLES_PER_BATCH, frame.samples.size)
        assertEquals(1070L, frame.samples[7].tsMs)
        assertEquals(10.5, frame.samples[7].kg, 1e-6)
    }

    @Test
    fun `trama demasiado corta lanza ProtocolException`() {
        assertThrows(SenseProtocol.ProtocolException::class.java) {
            SenseProtocol.parseForceFrame(byteArrayOf(0x01, 0x02))
        }
    }

    @Test
    fun `trama truncada lanza ProtocolException`() {
        val full = SenseProtocol.encodeForceFrame(
            seq = 0,
            samples = (0 until 8).map { SenseProtocol.ForceSample(it * 10L, it.toDouble()) },
        )
        val truncated = full.copyOf(full.size - 8)
        assertThrows(SenseProtocol.ProtocolException::class.java) {
            SenseProtocol.parseForceFrame(truncated)
        }
    }

    @Test
    fun `count mayor que SAMPLES_PER_BATCH lanza`() {
        val bytes = ByteArray(3 + SenseProtocol.SAMPLES_PER_BATCH * 8)
        bytes[0] = 0
        bytes[1] = 0
        bytes[2] = 9
        assertThrows(SenseProtocol.ProtocolException::class.java) {
            SenseProtocol.parseForceFrame(bytes)
        }
    }

    @Test
    fun `trama vacia es valida`() {
        val frame = SenseProtocol.parseForceFrame(
            SenseProtocol.encodeForceFrame(seq = 3, samples = emptyList()),
        )
        assertEquals(3, frame.seq)
        assertEquals(0, frame.samples.size)
    }

    @Test
    fun `sequenceGap detecta huecos y vueltas`() {
        assertEquals(0, SenseProtocol.sequenceGap(null, 5))
        assertEquals(0, SenseProtocol.sequenceGap(5, 6))
        assertEquals(2, SenseProtocol.sequenceGap(5, 8))
        assertEquals(0, SenseProtocol.sequenceGap(0xFFFF, 0))
        assertEquals(1, SenseProtocol.sequenceGap(0xFFFE, 0))
    }

    @Test
    fun `encodeCommand anade salto de linea y decodeResponse lo recorta`() {
        assertEquals("TARA\n", SenseProtocol.encodeCommand("TARA").toString(Charsets.UTF_8))
        assertEquals("CAL 10", SenseProtocol.decodeResponse(SenseProtocol.encodeCommand("CAL 10")))
        assertEquals(
            "GETCAL",
            SenseProtocol.decodeResponse(SenseProtocol.encodeCommand("GETCAL\n")),
        )
    }
}
