// Chalkin Sense - Métricas de señal
// Licencia: GPL-3.0

#include "signal.h"

void SignalMetrics::feed(float kg, uint32_t nowMs) {
  if (kg > PULL_THRESHOLD_KG) {
    if (!m_.active) {
      // Nuevo pull: abre sesión y arranca las métricas desde cero.
      m_.active = true;
      m_.sessionStartMs = nowMs;
      m_.peakKg = kg;
      m_.rfdKgS = 0.0f;
      m_.tutS = 0.0f;
    } else {
      if (kg > m_.peakKg) m_.peakKg = kg;

      // RFD: máxima pendiente en kg/s durante la ventana inicial.
      uint32_t dt = nowMs - lastMs_;
      if ((nowMs - m_.sessionStartMs) <= RFD_WINDOW_MS && dt > 0) {
        float slope = (kg - lastKg_) / ((float)dt / 1000.0f);
        if (slope > m_.rfdKgS) m_.rfdKgS = slope;
      }

      m_.tutS = (float)(nowMs - m_.sessionStartMs) / 1000.0f;
    }
  } else if (m_.active && kg < PULL_RELEASE_KG) {
    m_.active = false; // cierre de sesión; las métricas se conservan
  }

  lastKg_ = kg;
  lastMs_ = nowMs;
}

void SignalMetrics::reset() {
  m_ = Metrics{};
  lastKg_ = 0.0f;
  lastMs_ = 0;
}
