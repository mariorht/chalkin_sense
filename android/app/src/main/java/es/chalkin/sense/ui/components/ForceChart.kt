package es.chalkin.sense.ui.components

import android.graphics.Paint
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import es.chalkin.sense.domain.WINDOW_MS
import es.chalkin.sense.domain.WindowSample
import es.chalkin.sense.ui.theme.ChalkinBorder
import es.chalkin.sense.ui.theme.ChalkinMuted
import es.chalkin.sense.ui.theme.ChalkinOrange
import kotlin.math.max

@Composable
fun ForceChart(
    samples: List<WindowSample>,
    modifier: Modifier = Modifier,
    maxKg: Double = 60.0,
) {
    val labelPaint = remember {
        Paint(Paint.ANTI_ALIAS_FLAG).apply {
            textAlign = Paint.Align.RIGHT
        }
    }
    val emptyLabel = "—"
    Box(modifier = modifier.fillMaxWidth().height(190.dp)) {
        Canvas(Modifier.fillMaxSize()) {
            val plotLeft = 30.dp.toPx()
            val plotTop = 8.dp.toPx()
            val plotRight = size.width - 4.dp.toPx()
            val plotBottom = size.height - 14.dp.toPx()
            val plotWidth = (plotRight - plotLeft).coerceAtLeast(1f)
            val plotHeight = (plotBottom - plotTop).coerceAtLeast(1f)

            labelPaint.color = ChalkinMuted.toArgb()
            labelPaint.textSize = 10.sp.toPx()

            for (kg in 0..60 step 10) {
                val y = plotBottom - (kg / maxKg).toFloat() * plotHeight
                if (kg > 0) {
                    drawLine(
                        color = ChalkinBorder.copy(alpha = 0.75f),
                        start = Offset(plotLeft, y),
                        end = Offset(plotRight, y),
                        strokeWidth = 1.dp.toPx(),
                    )
                }
                if (kg % 20 == 0) {
                    drawContext.canvas.nativeCanvas.drawText(
                        "$kg",
                        plotLeft - 6.dp.toPx(),
                        y + 3.5.dp.toPx(),
                        labelPaint,
                    )
                }
            }

            drawLine(
                color = ChalkinBorder,
                start = Offset(plotLeft, plotBottom),
                end = Offset(plotRight, plotBottom),
                strokeWidth = 1.dp.toPx(),
            )

            if (samples.size >= 2) {
                val lastT = samples.last().tMs
                val startT = lastT - WINDOW_MS
                val step = max(1, samples.size / 900)
                val indexed = samples.filterIndexed { index, _ ->
                    index % step == 0 || index == samples.lastIndex
                }

                val line = Path()
                val area = Path()
                var firstX = 0f
                var lastX = 0f
                var started = false
                indexed.forEach { sample ->
                    val x = plotLeft +
                        ((sample.tMs - startT).toDouble() / WINDOW_MS).toFloat() * plotWidth
                    val y = plotBottom -
                        (sample.kg / maxKg).coerceIn(0.0, 1.0).toFloat() * plotHeight
                    if (!started) {
                        line.moveTo(x, y)
                        area.moveTo(x, plotBottom)
                        area.lineTo(x, y)
                        firstX = x
                        started = true
                    } else {
                        line.lineTo(x, y)
                        area.lineTo(x, y)
                    }
                    lastX = x
                }
                if (started) {
                    area.lineTo(lastX, plotBottom)
                    area.lineTo(firstX, plotBottom)
                    area.close()

                    drawPath(
                        path = area,
                        brush = Brush.verticalGradient(
                            colors = listOf(
                                ChalkinOrange.copy(alpha = 0.20f),
                                ChalkinOrange.copy(alpha = 0.02f),
                            ),
                            startY = plotTop,
                            endY = plotBottom,
                        ),
                    )
                    drawPath(
                        path = line,
                        color = ChalkinOrange,
                        style = Stroke(
                            width = 2.2.dp.toPx(),
                            cap = StrokeCap.Round,
                            join = StrokeJoin.Round,
                        ),
                    )
                }
            }
        }

        if (samples.size < 2) {
            Text(
                text = emptyLabel,
                color = ChalkinMuted,
                modifier = Modifier.align(Alignment.Center),
            )
        }
    }
}
