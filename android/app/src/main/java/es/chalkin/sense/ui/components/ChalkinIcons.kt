package es.chalkin.sense.ui.components

import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.path
import androidx.compose.ui.unit.dp

object ChalkinIcons {
    val Measure: ImageVector by lazy {
        ImageVector.Builder(
            name = "Measure",
            defaultWidth = 24.dp,
            defaultHeight = 24.dp,
            viewportWidth = 24f,
            viewportHeight = 24f,
        ).apply {
            path(
                fill = null,
                stroke = SolidColor(Color.Black),
                strokeLineWidth = 2.1f,
                strokeLineCap = StrokeCap.Round,
                strokeLineJoin = StrokeJoin.Round,
            ) {
                moveTo(2.5f, 12f)
                lineTo(6.5f, 12f)
                lineTo(9f, 5.5f)
                lineTo(13f, 18.5f)
                lineTo(16f, 10f)
                lineTo(21.5f, 10f)
            }
        }.build()
    }
}
