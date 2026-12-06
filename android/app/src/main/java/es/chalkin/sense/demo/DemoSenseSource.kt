package es.chalkin.sense.demo

import es.chalkin.sense.ble.SenseProtocol
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.asSharedFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlin.math.PI
import kotlin.math.sin
import kotlin.random.Random

/**
 * Fuente sintética de fuerza para el modo demo. Genera frames a 175 Hz en
 * lotes de 8 muestras, con pulls periódicos que cruzan los umbrales reales.
 */
class DemoSenseSource(private val scope: CoroutineScope) {
    private val _frames = MutableSharedFlow<SenseProtocol.ForceFrame>(extraBufferCapacity = 16)
    val frames: SharedFlow<SenseProtocol.ForceFrame> = _frames.asSharedFlow()

    private var job: Job? = null

    fun start() {
        if (job?.isActive == true) return
        job = scope.launch(Dispatchers.Default) {
            var seq = 0
            var sampleIndex = 0L
            val startNanos = System.nanoTime()
            while (isActive) {
                val elapsed = (System.nanoTime() - startNanos) / 1_000_000_000.0
                val samples = ArrayList<SenseProtocol.ForceSample>(SenseProtocol.SAMPLES_PER_BATCH)
                repeat(SenseProtocol.SAMPLES_PER_BATCH) { i ->
                    val t = elapsed + i * SAMPLE_PERIOD_S
                    val ts = (sampleIndex * 1_000.0 / SAMPLES_PER_SECOND).toLong()
                    sampleIndex += 1
                    samples += SenseProtocol.ForceSample(ts, forceAt(t))
                }
                _frames.emit(SenseProtocol.ForceFrame(seq = seq and 0xFFFF, samples = samples))
                seq += 1
                delay(FRAME_PERIOD_MS)
            }
        }
    }

    fun stop() {
        job?.cancel()
        job = null
    }

    private fun forceAt(t: Double): Double {
        val cycle = t % CYCLE_S
        val peak = 31.0 + 7.0 * sin(t / CYCLE_S * 2.0 * PI)
        val base = when {
            cycle < 2.0 -> 0.0
            cycle < 2.45 -> peak * ease((cycle - 2.0) / 0.45)
            cycle < 5.5 -> peak * (1.0 + 0.025 * sin((cycle - 2.45) * 7.0))
            cycle < 5.95 -> peak * (1.0 - ease((cycle - 5.5) / 0.45))
            else -> 0.0
        }
        return (base + Random.nextDouble(-0.08, 0.08)).coerceAtLeast(0.0)
    }

    private fun ease(x: Double): Double {
        val clamped = x.coerceIn(0.0, 1.0)
        return clamped * clamped * (3.0 - 2.0 * clamped)
    }

    companion object {
        private const val SAMPLES_PER_SECOND = 175.0
        private const val SAMPLE_PERIOD_S = 1.0 / SAMPLES_PER_SECOND
        private const val FRAME_PERIOD_MS = 46L
        private const val CYCLE_S = 9.0
    }
}
