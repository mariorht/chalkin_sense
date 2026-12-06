package es.chalkin.sense.ui.components

import java.util.Locale

fun formatOne(value: Double): String = String.format(Locale.getDefault(), "%.1f", value)

fun formatZero(value: Double): String = String.format(Locale.getDefault(), "%.0f", value)

fun formatThree(value: Double): String = String.format(Locale.getDefault(), "%.3f", value)

fun kgText(value: Double, decimals: Int = 1): String =
    String.format(Locale.getDefault(), "%.${decimals}f kg", value)

fun kgSText(value: Double): String =
    String.format(Locale.getDefault(), "%.0f kg/s", value)

fun hzText(value: Double): String =
    if (value <= 0.0) "— Hz" else String.format(Locale.getDefault(), "%.0f Hz", value)

fun secondsText(value: Double): String =
    String.format(Locale.getDefault(), "%.1f s", value)
