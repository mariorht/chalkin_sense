package es.chalkin.sense.ui.components

import android.app.Activity
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalView
import androidx.core.view.WindowCompat

/**
 * Fuerza el color de los iconos de la barra de estado.
 * [darkIcons] = true para fondos claros (onboarding, splash).
 */
@Composable
fun SetStatusBarIcons(darkIcons: Boolean) {
    val context = LocalContext.current
    val view = LocalView.current
    val window = (context as? Activity)?.window ?: return

    DisposableEffect(darkIcons, window, view) {
        val controller = WindowCompat.getInsetsController(window, view)
        val previous = controller.isAppearanceLightStatusBars
        controller.isAppearanceLightStatusBars = darkIcons
        onDispose {
            controller.isAppearanceLightStatusBars = previous
        }
    }
}
